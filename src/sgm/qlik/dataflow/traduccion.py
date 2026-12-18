"""Mapeo local de la IR SAS a un grafo lógico Qlik DataFlow."""

from __future__ import annotations

import re
from copy import deepcopy
from functools import lru_cache

from sgm.ir.formatos_usuario import FormatoUsuario
from sgm.ir.models import Column, Graph, Operator
from sgm.qlik.dataflow.aggregates import aggregate_node
from sgm.qlik.dataflow.basic import _SIMPLE_FIELD, _derive_nodes, _node
from sgm.qlik.dataflow.branches import lower_aggregate_consumer_map, lower_branched_map, lower_split
from sgm.qlik.dataflow.conditionals import dataflow_filter_configuration
from sgm.qlik.dataflow.filter_boolean import boolean_filter_nodes
from sgm.qlik.dataflow.frequency import frequency_nodes
from sgm.qlik.dataflow.group_last import (
    first_distinct_node,
    last_group_node,
    running_group_node,
    running_total_node,
)
from sgm.qlik.dataflow.lag_sas import lag_node
from sgm.qlik.dataflow.loop_sas import loop_candidate
from sgm.qlik.dataflow.merge_sas import merge_candidate, update_candidate
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowGraph, DataFlowNode
from sgm.qlik.dataflow.processors import distinct_node, join_node, sort_node, union_node
from sgm.qlik.dataflow.rename_fields import rename_fields_nodes
from sgm.qlik.dataflow.scalar_subqueries import scalar_subqueries
from sgm.qlik.dataflow.select import node_with_schema, output_fields, remove_fields_node
from sgm.qlik.dataflow.sort_sas import all_distinct_sort, duplicate_routes
from sgm.qlik.dataflow.sql_wildcard import left_projection
from sgm.qlik.dataflow.user_formats import expand_user_formats
from sgm.qlik.expresiones import render


def _projection_field(expression: object, input_dataset: object) -> str | None:
    if not isinstance(expression, str):
        return None
    if _SIMPLE_FIELD.fullmatch(expression):
        return expression
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)", expression)
    if (
        match is not None
        and isinstance(input_dataset, str)
        and input_dataset.rsplit(".", 1)[-1].casefold() == match.group(1).casefold()
    ):
        return match.group(2)
    return None


def _single_source_wildcard(assignments: object, dataset: object) -> bool:
    if not isinstance(dataset, str) or not isinstance(assignments, list) or len(assignments) != 1:
        return False
    item = assignments[0]
    return (
        isinstance(item, dict)
        and item.get("origin") == "columna"
        and item.get("target") == "*"
        and isinstance(item.get("expression"), str)
        and item["expression"].casefold() == dataset.rsplit(".", 1)[-1].casefold() + ".*"
    )


def _format_assignments(
    assignments: list, formats: list[FormatoUsuario], operator: Operator
) -> list[DataFlowNode] | None:
    fields = []
    for item in assignments:
        if not isinstance(item, dict) or set(item) != {"target", "expression"}:
            return None
        target, expression = item["target"], item["expression"]
        if not isinstance(target, str) or not _SIMPLE_FIELD.fullmatch(target):
            return None
        if not isinstance(expression, str):
            return None
        expanded = expand_user_formats(expression, formats)
        if expanded == expression or not re.fullmatch(r"(?i)PUT\s*\(.*\)", expression):
            return None
        if re.search(r"\b" + re.escape(target) + r"\b", expression, re.I):
            return None
        fields.append({"name": target, "expression": expanded})
    if not fields:
        return None
    return [
        DataFlowNode(
            operator.id,
            "Calculate fields",
            {"fields": fields},
            "parcial",
            ["Validar tipo, ancho y comparación del formato SAS."],
            list(operator.evidence),
        )
    ]


def _input_order(graph: Graph, operator_id: str) -> list[str]:
    """Colapsa operadores `read` internos que el grafo DataFlow no emite."""
    result = []
    for predecessor in graph.predecessors(operator_id):
        current = predecessor
        while graph.operator(current).kind == "read":
            parents = graph.predecessors(current)
            if len(parents) != 1:
                break
            current = parents[0]
        if current not in result:
            result.append(current)
    return result


def _projected_fields(graph: Graph, input_order: list[str]) -> list[str] | None:
    if len(input_order) != 1:
        return None
    producer = graph.operator(input_order[0])
    assignments = producer.params.get("assignments") if producer.kind == "derive" else None
    if not isinstance(assignments, list) or not assignments:
        return None
    fields = []
    for assignment in assignments:
        if not isinstance(assignment, dict):
            return None
        target, expression = assignment.get("target"), assignment.get("expression")
        if (
            assignment.get("origin") != "columna"
            or not isinstance(target, str)
            or not _SIMPLE_FIELD.fullmatch(target)
            or not isinstance(expression, str)
            or not _SIMPLE_FIELD.fullmatch(expression)
        ):
            return None
        fields.append(target)
    schema = producer.schema
    if not schema or [column.name for column in schema] != fields:
        return None
    return fields


def _nodes_for(
    operator: Operator,
    input_order: list[str],
    distinct_projection: list[str] | None = None,
    input_schema: list[Column] | None = None,
    positional_fields: list[str] | None = None,
    input_kind: str | None = None,
    input_dataset: str | None = None,
    formats: list[FormatoUsuario] | None = None,
    inherited_qualifiers: set[str] | None = None,
) -> list[DataFlowNode]:
    steps = operator.params.get("steps")
    if (
        operator.kind == "map"
        and steps == []
        and len(input_order) == 1
        and isinstance(operator.params.get("inputs"), list)
        and len(operator.params["inputs"]) == 1
        and set(operator.params) <= {"inputs", "outputs", "steps"}
    ):
        return []
    if operator.kind == "unsupported":
        candidate = loop_candidate(operator, input_order)
        if candidate:
            return [candidate]
    if operator.kind == "sort":
        all_sort = all_distinct_sort(operator.id, operator.params, operator.evidence, input_order)
        if all_sort:
            return [all_sort]
    if operator.kind != "map":
        if operator.kind == "stateful_row":
            last = (
                last_group_node(operator.id, operator.params, operator.evidence, input_order)
                or running_group_node(operator.id, operator.params, operator.evidence, input_order)
                or running_total_node(operator.id, operator.params, operator.evidence, input_order)
                or lag_node(operator.id, operator.params, operator.evidence, input_order)
            )
            if last:
                return [last]
        if (
            operator.kind == "unsupported"
            and operator.status == "reemplazado"
            and operator.params.get("reason") == "CONFIGURACION"
            and not operator.params.get("macro_refs")
            and re.fullmatch(
                r"(?is)\s*(?:filename\s+[A-Za-z_]\w*\s+'[^'&%]*'"
                r"|libname\s+[A-Za-z_]\w*\s+(?:clear|'[^'&%]*'|"
                r"[A-Za-z_]\w*(?:\s+[A-Za-z_]\w*=[A-Za-z_0-9]+)*))\s*",
                str(operator.params.get("statement", "")),
            )
        ):
            return []
        if (
            operator.kind == "unsupported"
            and operator.status == "reemplazado"
            and operator.params.get("reason") == "CONFIGURACION"
            and not operator.params.get("macro_refs")
            and re.fullmatch(
                r"(?is)%let\s+[A-Za-z_]\w*\s*=\s*(?:[^&%]*|%str\([^()&%]*\))",
                str(operator.params.get("statement", "")),
            )
        ):
            return []
        if operator.kind == "filter":
            expanded = boolean_filter_nodes(
                operator.id, operator.params.get("expression"), operator.evidence
            )
            if expanded:
                return expanded
        if operator.kind == "split":
            destinations = operator.params.get("targets")
            target = operator.params.get("target")
            if not destinations and isinstance(target, str) and target:
                destinations = [target]
            if isinstance(destinations, list) and len(destinations) == 1:
                condition = operator.params.get("condition")
                if not condition:
                    return []
                config = (
                    dataflow_filter_configuration(condition)
                    if operator.params.get("branch") == "then"
                    else None
                )
                if config is not None:
                    return [
                        DataFlowNode(
                            id=operator.id,
                            kind="Filter",
                            params={"filter_config": config, "source_expression": condition},
                            status="parcial",
                            notes=[
                                "La condición IF se convierte a comparaciones DataFlow; el "
                                "tratamiento de missing/NULL requiere validación del motor."
                            ],
                            evidence=list(operator.evidence),
                        )
                    ]
        if operator.kind == "read" and input_order:
            if len(input_order) == 1:
                return []
            return [
                DataFlowNode(
                    id=operator.id,
                    kind="Pending:read",
                    params=deepcopy(operator.params),
                    status="pendiente",
                    notes=["La lectura interna tiene más de una entrada en la IR."],
                    evidence=list(operator.evidence),
                )
            ]
        if operator.kind in {"select", "rename"}:
            fields = [column.name for column in input_schema] if input_schema else None
            if operator.kind == "rename" and not fields:
                renamed = rename_fields_nodes(operator.id, operator.params, operator.evidence)
                if renamed:
                    return renamed
            if operator.kind == "select" and operator.params.get("mode") == "drop" and not fields:
                return [
                    remove_fields_node(operator.id, operator.params, operator.evidence, input_order)
                ]
            mapped = node_with_schema(
                operator.id, operator.kind, operator.params, operator.evidence, input_order, fields
            )
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "derive":
            assignments = operator.params.get("assignments")
            if formats and isinstance(assignments, list):
                expanded = _format_assignments(assignments, formats, operator)
                if expanded is not None:
                    return expanded
            if (
                operator.origin == "proc_sql_work"
                and input_kind == "read"
                and len(input_order) == 1
                and _single_source_wildcard(assignments, input_dataset)
            ):
                return []
            if distinct_projection:
                return [
                    DataFlowNode(
                        id=operator.id,
                        kind="Select fields",
                        params={
                            "mode": "keep",
                            "names": list(distinct_projection),
                            "input_order": list(input_order),
                            "source_params": deepcopy(operator.params),
                        },
                        status="parcial",
                        notes=[
                            "La proyección explícita SQL requiere validar el esquema de entrada."
                        ],
                        evidence=list(operator.evidence),
                    )
                ]
            assignments = operator.params.get("assignments")
            if (
                operator.origin == "proc_sql_work"
                and input_kind == "read"
                and len(input_order) == 1
                and isinstance(assignments, list)
                and assignments
                and all(
                    isinstance(item, dict)
                    and item.get("origin") == "columna"
                    and isinstance(item.get("target"), str)
                    and _SIMPLE_FIELD.fullmatch(item["target"])
                    and _projection_field(item.get("expression"), input_dataset) is not None
                    for item in assignments
                )
            ):
                names = [
                    _projection_field(item["expression"], input_dataset) for item in assignments
                ]
                outputs = [item["target"] for item in assignments]
                if len({name.casefold() for name in names}) == len(names) and len(
                    {name.casefold() for name in outputs}
                ) == len(outputs):
                    pairs = [
                        [source, target]
                        for source, target in zip(names, outputs, strict=True)
                        if source != target
                    ]
                    return [
                        DataFlowNode(
                            id=operator.id,
                            kind="Select fields",
                            params={
                                "mode": "keep",
                                "names": names,
                                "pairs": pairs,
                                "input_order": list(input_order),
                                "source_params": deepcopy(operator.params),
                            },
                            status="parcial",
                            notes=[
                                "La proyección SQL resuelve campos simples de una entrada; falta "
                                "validar el esquema y su configuración en Qlik DataFlow."
                            ],
                            evidence=list(operator.evidence),
                        )
                    ]
            return _derive_nodes(
                operator.id,
                operator.params,
                operator.evidence,
                input_schema,
                sql_projection=operator.origin == "proc_sql_work" and len(input_order) == 1,
                sql_expressions=operator.origin == "proc_sql_work",
            )
        if operator.kind == "join":
            if operator.origin == "data_step" and operator.params.get("join_type") is None:
                candidate = merge_candidate(
                    operator.id,
                    {**operator.params, "join_type": "full"},
                    operator.evidence,
                    input_order,
                )
                if candidate:
                    return [candidate]
            merge = merge_candidate(
                operator.id, operator.params, operator.evidence, input_order
            ) or update_candidate(operator.id, operator.params, operator.evidence, input_order)
            if merge:
                return [merge]
            mapped = join_node(operator.id, operator.params, operator.evidence, input_order)
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "union":
            mapped = union_node(operator.id, operator.params, operator.evidence, input_order)
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "sort":
            mapped = sort_node(
                operator.id,
                operator.params,
                operator.evidence,
                input_order,
                positional_fields,
            )
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "dedup":
            params = deepcopy(operator.params)
            if distinct_projection:
                params["sql_distinct_projection"] = True
            mapped = distinct_node(operator.id, params, operator.evidence, input_order)
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "aggregate":
            return [
                aggregate_node(
                    operator.id,
                    operator.params,
                    operator.evidence,
                    input_order,
                    input_schema,
                    input_kind,
                )
            ]
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if "branches" in operator.params:
        return [
            DataFlowNode(
                id=operator.id,
                kind="Pending:map",
                params=deepcopy(operator.params),
                status="pendiente",
                notes=[
                    "El map conserva salidas SAS separadas; el contrato lógico no representa "
                    "puertos de salida por arista para conectar Fork y filtros sin mezclar ramas."
                ],
                evidence=list(operator.evidence),
            )
        ]
    if not isinstance(steps, list) or not steps:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]

    nodes = []
    renamed_keep_fields = None
    schema_fields = [column.name for column in input_schema] if input_schema else None
    join_qualifiers = set(inherited_qualifiers or ())
    for index, step in enumerate(steps, 1):
        step_id = f"{operator.id}:step:{index}"
        kind = str(step.get("kind", "unknown"))
        step_params = step.get("params") if isinstance(step.get("params"), dict) else {}
        if kind == "derive":
            if step_params.get("assignments") == [] and set(step_params).issubset(
                {"assignments", "outputs"}
            ):
                continue
            assignments = step_params.get("assignments")
            if index > 1 and any(step.get("kind") == "join" for step in steps[: index - 1]):
                wildcard = left_projection(
                    step_id, assignments, join_qualifiers, input_order, operator.evidence
                )
                if wildcard:
                    nodes.append(wildcard)
                    schema_fields = None
                    continue
            if (
                index == 2
                and steps[0].get("kind") == "filter"
                and input_kind == "read"
                and _single_source_wildcard(assignments, input_dataset)
            ):
                continue
            if (
                index > 1
                and isinstance(assignments, list)
                and assignments
                and all(
                    isinstance(item, dict)
                    and item.get("origin") == "columna"
                    and isinstance(item.get("target"), str)
                    and _SIMPLE_FIELD.fullmatch(item["target"])
                    and isinstance(item.get("expression"), str)
                    and re.fullmatch(r"[A-Za-z_]\w*\.[A-Za-z_]\w*", item["expression"])
                    and item["expression"].split(".")[0].casefold()
                    == str(input_dataset or "").rsplit(".", 1)[-1].casefold()
                    for item in assignments
                )
            ):
                names = [item["expression"].split(".")[1] for item in assignments]
                targets = [item["target"] for item in assignments]
                if len(set(map(str.casefold, names))) == len(names) and len(
                    set(map(str.casefold, targets))
                ) == len(targets):
                    nodes.append(
                        DataFlowNode(
                            step_id,
                            "Select fields",
                            {
                                "mode": "keep",
                                "names": names,
                                "pairs": [
                                    [a, b] for a, b in zip(names, targets, strict=True) if a != b
                                ],
                            },
                            "parcial",
                            ["Proyección de una fuente SQL; validar esquema."],
                            list(operator.evidence),
                        )
                    )
                    schema_fields = targets
                    continue
            if join_qualifiers and isinstance(assignments, list) and assignments:
                fields = []
                for item in assignments:
                    if not isinstance(item, dict) or not isinstance(item.get("target"), str):
                        break
                    target, expression = item["target"], item.get("expression")
                    if not _SIMPLE_FIELD.fullmatch(target) or not isinstance(expression, str):
                        break
                    if item.get("origin") == "columna":
                        parts = expression.split(".")
                        if len(parts) != 2 or parts[0].casefold() not in join_qualifiers:
                            break
                        if not _SIMPLE_FIELD.fullmatch(parts[1]):
                            break
                        rendered = f"[{parts[1]}]"
                    elif re.match(r"(?i)^CASE\s+WHEN\s+", expression):
                        translated = render(
                            expression,
                            contexto="dataflow",
                            sql=True,
                            columna=lambda table, field: field,
                        )
                        if translated.texto is None or any(
                            match.casefold() not in join_qualifiers
                            for match in re.findall(r"\b([A-Za-z_]\w*)\.[A-Za-z_]\w*", expression)
                        ):
                            break
                        rendered = translated.texto
                    else:
                        break
                    fields.append({"name": target, "expression": rendered})
                if len(fields) == len(assignments) and any(
                    re.match(r"(?i)^CASE\s+WHEN\s+", item["expression"]) for item in assignments
                ):
                    nodes.append(
                        DataFlowNode(
                            step_id,
                            "Calculate fields",
                            {"fields": fields},
                            "parcial",
                            notes=[
                                "CASE SQL sobre campos del join; NULL y nombres "
                                "requieren validación."
                            ],
                            evidence=list(operator.evidence),
                        )
                    )
                    schema_fields = None
                    continue
            if join_qualifiers and isinstance(assignments, list):
                normalized = []
                for item in assignments:
                    if not isinstance(item, dict) or not isinstance(item.get("expression"), str):
                        normalized.append(item)
                        continue
                    expression = item["expression"]
                    match = re.fullmatch(
                        r"(?i)COALESCE\s*\(\s*([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s*,\s*"
                        r"('(?:[A-Za-z0-9_ ]*)'|[+-]?\d+)\s*\)",
                        expression,
                    )
                    if match and match.group(1).casefold() in join_qualifiers:
                        field, fallback = match.group(2, 3)
                        target = item.get("target")
                        if isinstance(target, str) and _SIMPLE_FIELD.fullmatch(target):
                            normalized.append({**item, "qlik_coalesce": (field, fallback)})
                            continue
                    normalized.append(item)
                if normalized != assignments and all(
                    isinstance(item, dict)
                    and isinstance(item.get("target"), str)
                    and _SIMPLE_FIELD.fullmatch(item["target"])
                    for item in normalized
                ):
                    if all(
                        isinstance(item, dict)
                        and (
                            item.get("qlik_coalesce")
                            or (
                                item.get("origin") == "columna"
                                and isinstance(item.get("expression"), str)
                                and len(item["expression"].split(".")) == 2
                                and item["expression"].split(".")[0].casefold() in join_qualifiers
                                and _SIMPLE_FIELD.fullmatch(item["expression"].split(".")[1])
                            )
                        )
                        for item in normalized
                    ):
                        fields = []
                        for item in normalized:
                            if "qlik_coalesce" in item:
                                field, fallback = item["qlik_coalesce"]
                                rendered = f"If(IsNull([{field}]), {fallback}, [{field}])"
                            else:
                                field = item["expression"].rsplit(".", 1)[-1]
                                rendered = f"[{field}]"
                            fields.append({"name": item["target"], "expression": rendered})
                        nodes.append(
                            DataFlowNode(
                                step_id,
                                "Calculate fields",
                                {"fields": fields},
                                "parcial",
                                notes=[
                                    "COALESCE con literal conserva la sustitución de NULL; "
                                    "missing SAS y tipos requieren validación."
                                ],
                                evidence=list(operator.evidence),
                            )
                        )
                        schema_fields = None
                        continue
            if (
                index > 1
                and isinstance(assignments, list)
                and assignments
                and set(step_params) <= {"assignments", "outputs"}
                and all(
                    isinstance(item, dict)
                    and item.get("origin") == "columna"
                    and isinstance(item.get("target"), str)
                    and _SIMPLE_FIELD.fullmatch(item["target"])
                    and isinstance(item.get("expression"), str)
                    and (
                        _SIMPLE_FIELD.fullmatch(item["expression"])
                        or (
                            index == 2
                            and steps[0].get("kind") == "filter"
                            and input_kind == "read"
                            and _projection_field(item["expression"], input_dataset) is not None
                        )
                        or (
                            len(item["expression"].split(".")) == 2
                            and item["expression"].split(".")[0].casefold() in join_qualifiers
                            and _SIMPLE_FIELD.fullmatch(item["expression"].split(".")[1])
                        )
                    )
                    for item in assignments
                )
            ):
                names = [item["expression"].rsplit(".", 1)[-1] for item in assignments]
                targets = [item["target"] for item in assignments]
                # Un nombre repetido en las entradas de un Join necesita desambiguación.
                # La proyección no puede reconstruir dos campos con el mismo nombre.
                if len({name.casefold() for name in names}) == len(names) and len(
                    {name.casefold() for name in targets}
                ) == len(targets):
                    nodes.append(
                        DataFlowNode(
                            step_id,
                            "Select fields",
                            {
                                "mode": "keep",
                                "names": names,
                                "pairs": [
                                    [a, b] for a, b in zip(names, targets, strict=True) if a != b
                                ],
                            },
                            "parcial",
                            notes=["Proyección explícita de columnas SAS."],
                            evidence=list(operator.evidence),
                        )
                    )
                    schema_fields = targets
                    continue
            nodes.extend(
                _derive_nodes(
                    step_id,
                    step_params,
                    operator.evidence,
                    input_schema if index == 1 else None,
                    sql_projection=index > 1 and steps[index - 2].get("kind") in {"filter", "join"},
                )
            )
            schema_fields = None
        elif kind == "join":
            mapped = join_node(
                step_id,
                step_params,
                operator.evidence,
                input_order if index == 1 else [],
            )
            nodes.append(mapped or _node(step_id, kind, step_params, operator.evidence))
            if mapped is not None and mapped.kind == "Join":
                join_qualifiers.update({
                    key.rsplit(".", 1)[0].casefold()
                    for pair in step_params.get("keys", [])
                    for key in pair
                    if isinstance(key, str) and "." in key
                })
            schema_fields = None
        elif kind in {"select", "rename"}:
            if kind == "rename" and schema_fields is None and index < len(steps):
                following = steps[index]
                keep = following.get("params", {})
                pairs = step_params.get("pairs")
                names = keep.get("names")
                renamed = rename_fields_nodes(step_id, step_params, operator.evidence)
                if (
                    following.get("kind") == "select"
                    and keep.get("mode") == "keep"
                    and isinstance(names, list)
                    and len(names) > 1
                    and all(isinstance(n, str) and _SIMPLE_FIELD.fullmatch(n) for n in names)
                    and renamed
                    and {b.casefold() for _, b in pairs} <= {n.casefold() for n in names}
                ):
                    nodes.extend(renamed)
                    renamed_keep_fields = names
                    continue
            if kind == "select" and renamed_keep_fields is not None:
                nodes.append(
                    DataFlowNode(
                        step_id,
                        "Select fields",
                        {"mode": "keep", "names": renamed_keep_fields},
                        "parcial",
                        ["KEEP explícito tras RENAME; validar esquema."],
                        list(operator.evidence),
                    )
                )
                schema_fields = renamed_keep_fields
                renamed_keep_fields = None
                continue
            if kind == "rename" and schema_fields is None and index == len(steps):
                renamed = rename_fields_nodes(step_id, step_params, operator.evidence)
                if renamed:
                    nodes.extend(renamed)
                    continue
            if kind == "select" and step_params.get("mode") == "drop" and schema_fields is None:
                nodes.append(
                    remove_fields_node(
                        step_id,
                        step_params,
                        operator.evidence,
                        input_order if index == 1 else [],
                    )
                )
                continue
            mapped = node_with_schema(
                step_id,
                kind,
                step_params,
                operator.evidence,
                input_order if index == 1 else [],
                schema_fields,
            )
            if mapped is None:
                mapped = _node(step_id, kind, step_params, operator.evidence)
                schema_fields = None
            else:
                schema_fields = output_fields(mapped)
            nodes.append(mapped)
        else:
            if kind == "filter":
                expanded = boolean_filter_nodes(
                    step_id, step_params.get("expression"), operator.evidence
                )
                if expanded:
                    nodes.extend(expanded)
                    continue
            nodes.append(_node(step_id, kind, step_params, operator.evidence))
            if kind not in {"filter", "sort"}:
                schema_fields = None
    return nodes or [_node(operator.id, operator.kind, operator.params, operator.evidence)]


def map_graph(graph: Graph, formats: list[FormatoUsuario] | None = None) -> DataFlowGraph:
    """Representa la IR sin certificar equivalencias ni crear recursos Qlik."""

    def continuation_reaches_write(op_id: str) -> bool:
        pending = [edge.dst for edge in graph.out_edges(op_id) if edge.dataset == "(interno)"]
        visited = set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            if graph.operator(current).kind in {"write", "write_file"}:
                return True
            pending.extend(graph.successors(current))
        return False

    distinct_projections = {}
    dead_continuations = set()
    for op_id in graph.topological():
        operator = graph.operator(op_id)
        if operator.kind != "dedup" or operator.origin != "proc_sql_work":
            continue
        predecessors = graph.predecessors(op_id)
        projection = graph.operator(predecessors[0]) if len(predecessors) == 1 else None
        assignments = projection.params.get("assignments") if projection else None
        projected = assignments
        if projection and projection.kind == "map":
            steps = projection.params.get("steps", [])
            if steps and steps[-1].get("kind") == "derive":
                projected = steps[-1].get("params", {}).get("assignments")
        names = operator.params.get("by")
        if (
            isinstance(names, list)
            and names
            and all(isinstance(n, str) and _SIMPLE_FIELD.fullmatch(n) for n in names)
            and operator.schema
            and [c.name.casefold() for c in operator.schema] == [n.casefold() for n in names]
            and operator.params.get("keep") == "first"
            and not operator.params.get("duplicate_outputs")
            and isinstance(projected, list)
            and len(projected) == len(names)
            and all(
                isinstance(item, dict)
                and item.get("origin") == "columna"
                and item.get("target") == name
                and isinstance(item.get("expression"), str)
                and (
                    item["expression"].rsplit(".", 1)[-1].casefold() == name.casefold()
                    or re.fullmatch(r"[A-Za-z_]\w*\.[A-Za-z_]\w*", item["expression"])
                )
                for item, name in zip(projected, names, strict=True)
            )
        ):
            distinct_projections[op_id] = names
        predecessors = graph.predecessors(op_id)
        if len(predecessors) != 1:
            continue
        projection = graph.operator(predecessors[0])
        assignments = projection.params.get("assignments")
        names = operator.params.get("by")
        if (
            projection.kind == "derive"
            and isinstance(assignments, list)
            and assignments
            and isinstance(names, list)
            and [item.get("target") for item in assignments if isinstance(item, dict)] == names
            and all(
                isinstance(item, dict)
                and item.get("target") == item.get("expression")
                and item.get("origin") == "columna"
                for item in assignments
            )
        ):
            distinct_projections[op_id] = names
            distinct_projections[projection.id] = names
    by_operator = {}
    branch_maps = {}
    schema_by_operator = {operator.id: operator.schema for operator in graph.operators()}
    for operator in graph.operators():
        lengths = operator.params.get("input_lengths")
        types = operator.params.get("input_types")
        if (
            operator.kind == "read_file"
            and not operator.schema
            and isinstance(lengths, dict)
            and isinstance(types, dict)
        ):
            schema_by_operator[operator.id] = [
                Column(name, "String", length, "derived")
                for name, length in lengths.items()
                if types.get(name) == "caracter" and type(length) is int and 0 < length <= 64
            ]
    for op_id in graph.topological():
        operator = graph.operator(op_id)
        parents = graph.predecessors(op_id)
        if operator.kind == "read" and len(parents) == 1:
            schema_by_operator[op_id] = schema_by_operator.get(parents[0])
        elif operator.kind == "derive" and operator.schema:
            schema_by_operator[op_id] = [
                Column(c.name, c.type, c.length, "derived") if c.source == "code" else c
                for c in operator.schema
            ]
    scalar_input_routes = {}
    for op_id in graph.topological():
        input_order = _input_order(graph, op_id)
        predecessors = graph.predecessors(op_id)
        input_schema = schema_by_operator.get(input_order[0]) if len(input_order) == 1 else None
        operator = graph.operator(op_id)
        if operator.kind == "unsupported":
            frequency = frequency_nodes(operator, input_order, graph)
            if frequency:
                by_operator[op_id] = frequency
                continue
        if operator.kind == "aggregate":
            scalar = scalar_subqueries(graph, operator)
            if scalar:
                by_operator[op_id] = [scalar]
                continue
        if operator.kind == "map" and len(input_order) > 2:
            steps = operator.params.get("steps") or []
            if steps and steps[0].get("kind") == "join":
                def ancestors(start):
                    found, pending = set(), list(graph.predecessors(start))
                    while pending:
                        current = pending.pop()
                        if current not in found:
                            found.add(current)
                            pending.extend(graph.predecessors(current))
                    return found

                inherited = set().union(*(ancestors(i) for i in input_order))
                reduced = [i for i in input_order if i not in inherited]
                if len(reduced) == 2:
                    input_order = reduced
        if operator.kind == "map" and len(input_order) in {2, 3}:
            steps = operator.params.get("steps")
            if isinstance(steps, list) and steps and steps[0].get("kind") == "join":
                join_params = dict(steps[0].get("params") or {})
                flags = []
                for source in input_order:
                    reads = [
                        graph.operator(p)
                        for p in predecessors
                        if graph.operator(p).kind == "read" and source in _input_order(graph, p)
                    ]
                    flags.append(reads[0].params.get("in") if len(reads) == 1 else None)
                if all(isinstance(flag, str) for flag in flags):
                    join_params["in_flags"] = flags
                    candidate = merge_candidate(
                        operator.id + ":merge", join_params, operator.evidence, input_order
                    )
                    if candidate and len(steps) == 2 and steps[1].get("kind") == "select":
                        names = steps[1].get("params", {}).get("names")
                        if isinstance(names, list) and all(
                            isinstance(n, str) and _SIMPLE_FIELD.fullmatch(n) for n in names
                        ):
                            by_operator[op_id] = [
                                candidate,
                                DataFlowNode(
                                    operator.id,
                                    "Select fields",
                                    {"mode": "keep", "names": names},
                                    "parcial",
                                    ["Validar indicadores IN= y missing."],
                                    operator.evidence,
                                ),
                            ]
                            continue
        if operator.kind == "dedup" and len(predecessors) == 1:
            previous = graph.operator(predecessors[0])
            if (
                previous.kind == "sort"
                and previous.params.get("by") == operator.params.get("by")
                and not any(previous.params.get("descending") or [])
            ):
                routed = duplicate_routes(
                    operator.id, operator.params, operator.evidence, input_order
                )
                if routed:
                    by_operator[op_id] = routed.nodes
                    branch_maps[op_id] = routed
                    continue
                distinct = first_distinct_node(
                    operator.id, operator.params, operator.evidence, input_order
                )
                if distinct:
                    by_operator[op_id] = [distinct]
                    continue
        if (
            operator.kind == "derive"
            and len(predecessors) == 1
            and graph.operator(predecessors[0]).kind == "split"
            and not graph.successors(op_id)
            and not operator.params.get("outputs")
            and set(operator.params) <= {"assignments", "modo", "declared_outputs", "outputs"}
            and isinstance(operator.params.get("assignments"), list)
            and all(
                isinstance(item, dict)
                and set(item) <= {"target", "expression", "origin"}
                and isinstance(item.get("target"), str)
                and _SIMPLE_FIELD.fullmatch(item["target"])
                and isinstance(item.get("expression"), str)
                and re.fullmatch(r"[+-]?\d+|[A-Za-z_]\w*(?:\s*[+*-]\s*\d+)?", item["expression"])
                for item in operator.params["assignments"]
            )
        ):
            by_operator[op_id] = []
            continue
        if operator.kind == "split":
            split = lower_split(operator.id, operator.params, operator.evidence, len(input_order))
            if split is not None:
                by_operator[op_id] = split.nodes
                branch_maps[op_id] = split
                continue
        if operator.kind == "map" and "branches" in operator.params:
            consumers = {
                consumer_id: {
                    "kind": graph.operator(consumer_id).kind,
                    **graph.operator(consumer_id).params,
                }
                for consumer_id in graph.successors(op_id)
            }
            routed = lower_aggregate_consumer_map(
                operator.id, operator.params, operator.evidence, len(input_order), consumers
            )
            if routed is not None and set(routed.consumers) == set(consumers):
                by_operator[op_id] = routed.nodes
                branch_maps[op_id] = routed
                for consumer_id, endpoint in routed.consumers.items():
                    scalar_input_routes[consumer_id] = (endpoint[0], input_schema)
                continue
            lowered = lower_branched_map(
                operator.id, operator.params, operator.evidence, len(input_order)
            )
            if lowered is not None and lowered.continuation is not None:
                if not continuation_reaches_write(op_id):
                    internal = [
                        edge.dst for edge in graph.out_edges(op_id) if edge.dataset == "(interno)"
                    ]
                    if internal and all(
                        graph.operator(dst).kind == "derive"
                        and not graph.successors(dst)
                        and not graph.operator(dst).params.get("outputs")
                        and set(graph.operator(dst).params).issubset(
                            {"assignments", "modo", "declared_outputs", "outputs"}
                        )
                        and all(
                            isinstance(item, dict)
                            and set(item).issubset({"target", "expression", "origin"})
                            and isinstance(item.get("target"), str)
                            and _SIMPLE_FIELD.fullmatch(item["target"])
                            and item.get("origin") in {None, "columna"}
                            and isinstance(item.get("expression"), str)
                            and re.fullmatch(
                                r"[+-]?\d+|[A-Za-z_]\w*(?:\s*[+*-]\s*\d+)?",
                                item["expression"],
                            )
                            for item in graph.operator(dst).params.get("assignments", [])
                        )
                        for dst in internal
                    ):
                        dead_continuations.update(internal)
                    else:
                        lowered = None
            if lowered is not None:
                by_operator[op_id] = lowered.nodes
                if lowered.entry is not None:
                    branch_maps[op_id] = lowered
                continue
        if op_id in dead_continuations:
            by_operator[op_id] = []
            continue
        original_input_order = input_order
        routed_input = scalar_input_routes.get(op_id)
        if routed_input is not None:
            input_order = [routed_input[0]]
            input_schema = routed_input[1]
        qualifiers = set()
        if operator.kind == "map" and any(
            step.get("kind") == "join" for step in operator.params.get("steps", [])
        ):
            visited, pending = set(), list(input_order)
            while pending:
                upstream_id = pending.pop()
                if upstream_id in visited:
                    continue
                visited.add(upstream_id)
                upstream = graph.operator(upstream_id)
                upstream_steps = upstream.params.get("steps", []) if upstream.kind == "map" else []
                joins = [upstream.params] if upstream.kind == "join" else [
                    step.get("params", {}) for step in upstream_steps if step.get("kind") == "join"
                ]
                for join in joins:
                    for pair in join.get("keys", []):
                        for key in pair:
                            if isinstance(key, str) and "." in key:
                                qualifiers.add(key.rsplit(".", 1)[0].casefold())
                if joins:
                    pending.extend(_input_order(graph, upstream_id))
        by_operator[op_id] = _nodes_for(
            operator,
            input_order,
            distinct_projections.get(op_id),
            input_schema,
            _projected_fields(graph, original_input_order),
            "filter"
            if routed_input
            else graph.operator(predecessors[0]).kind
            if len(predecessors) == 1
            else None,
            graph.operator(predecessors[0]).params.get("dataset")
            if len(predecessors) == 1
            else None,
            formats,
            qualifiers,
        )
    nodes = [node for group in by_operator.values() for node in group]
    edges = []
    for op_id, group in by_operator.items():
        if op_id not in branch_maps:
            edges.extend(
                DataFlowEdge(left.id, right.id, "(interno)")
                for left, right in zip(group, group[1:], strict=False)
            )
    edges.extend(edge for branch_map in branch_maps.values() for edge in branch_map.edges)
    node_by_id = {node.id: node for node in nodes}

    @lru_cache(maxsize=None)
    def nearest_source(op_id: str, dataset: str) -> tuple[tuple[DataFlowNode, str], ...]:
        if op_id in branch_maps:
            endpoint = branch_maps[op_id].outputs.get(dataset.casefold())
            if endpoint is None and dataset == "(interno)":
                endpoint = branch_maps[op_id].continuation
            if endpoint is None:  # el Map no produce esa salida: sin arista, queda pendiente
                return ()
            return ((node_by_id[endpoint[0]], endpoint[1]),)
        if by_operator[op_id]:
            return ((by_operator[op_id][-1], "DEFAULT"),)
        return tuple(
            endpoint
            for predecessor in graph.predecessors(op_id)
            for endpoint in nearest_source(predecessor, dataset)
        )

    @lru_cache(maxsize=None)
    def nearest_target(op_id: str) -> tuple[DataFlowNode, ...]:
        if op_id in branch_maps:
            return (node_by_id[branch_maps[op_id].entry],)
        if by_operator[op_id]:
            return (by_operator[op_id][0],)
        return tuple(
            node for successor in graph.successors(op_id) for node in nearest_target(successor)
        )

    # Los JOIN de mapas terminan en un nodo con sufijo. Resolver los ids
    # logicos a sus endpoints evita reconectar lecturas auxiliares heredadas.
    join_sources = {}
    for node in nodes:
        if node.kind != "Join":
            continue
        order = node.params.get("input_order", [])
        endpoints = [
            nearest_source(source, "(interno)") for source in order
        ]
        if all(len(items) == 1 for items in endpoints):
            resolved = [items[0][0].id for items in endpoints]
            if len(set(resolved)) == len(resolved):
                node.params["input_order"] = resolved
                join_sources[node.id] = set(resolved)
    mapped_edges = {}
    for edge in graph.edges():
        routed_source = branch_maps.get(edge.src)
        if routed_source is not None and edge.dst in routed_source.consumers:
            endpoint = routed_source.consumers[edge.dst]
            sources = ((node_by_id[endpoint[0]], endpoint[1]),)
        else:
            sources = nearest_source(edge.src, edge.dataset)
        for source, source_port in sources:
            for target in nearest_target(edge.dst):
                if target.kind == "Join" and target.params.get("input_order") and (
                    source.id not in join_sources.get(target.id, set(target.params["input_order"]))
                ):
                    continue
                mapped_edges.setdefault(
                    (source.id, target.id, source_port),
                    DataFlowEdge(source.id, target.id, edge.dataset, source_port),
                )
    for node in nodes:
        if node.kind == "Script" and "SGM_FREQ_" in node.params.get("script", ""):
            order = node.params["input_order"]
            if len(order) == 1:
                endpoints = nearest_source(order[0], "(interno)")
                if len(endpoints) == 1:
                    resolved = endpoints[0][0].id
                    node.params["script"] = node.params["script"].replace(
                        f"[LOCAL_ONLY_{order[0]}]", f"[LOCAL_ONLY_{resolved}]"
                    )
                    node.params["input_order"] = [resolved]
            continue
        if node.kind != "Script" or "SGM_SCALAR_" not in node.params.get("script", ""):
            continue
        resolved = []
        for source in node.params["input_order"]:
            endpoints = nearest_source(source, "(interno)")
            if len(endpoints) != 1:
                break
            resolved.append(endpoints[0][0].id)
        if len(resolved) != len(node.params["input_order"]):
            continue
        script = node.params["script"]
        for old, new in zip(node.params["input_order"], resolved, strict=True):
            script = script.replace(f"[LOCAL_ONLY_{old}]", f"[LOCAL_ONLY_{new}]")
            mapped_edges.setdefault(
                (new, node.id, "DEFAULT"), DataFlowEdge(new, node.id, "(subconsulta)")
            )
        node.params["script"] = script
        node.params["input_order"] = resolved
    edges.extend(mapped_edges.values())
    node_order = {node.id: index for index, node in enumerate(nodes)}
    edges.sort(key=lambda edge: node_order[edge.src])
    return DataFlowGraph(nodes=nodes, edges=edges)
