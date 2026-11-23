"""Mapeo local de la IR SAS a un grafo lógico Qlik DataFlow."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Column, Evidence, Graph, Operator
from sgm.qlik_dataflow_aggregates import aggregate_node
from sgm.qlik_dataflow_models import DataFlowEdge, DataFlowGraph, DataFlowNode
from sgm.qlik_dataflow_processors import distinct_node, join_node, sort_node, union_node
from sgm.qlik_dataflow_select import node_with_schema, output_fields

_MAPPED_KINDS = {
    "read": "Source",
    "filter": "Filter",
    "select": "Select fields",
    "rename": "Select fields",
    "aggregate": "Aggregate",
    "write": "Target",
}

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INTEGER = re.compile(r"^\d+$")


def _qlik_expression(expression: str) -> tuple[str, set[str]] | None:
    expression = expression.strip()
    if _SIMPLE_FIELD.fullmatch(expression):
        return f"[{expression}]", {expression.casefold()}

    operand = r"[A-Za-z_][A-Za-z0-9_]*|\d+"
    match = re.fullmatch(
        rf"(?P<left>{operand})\s*(?P<operator>[+*\-])\s*(?P<right>{operand})",
        expression,
    )
    if match is None:
        return None

    rendered = []
    fields = set()
    for value in (match["left"], match["right"]):
        if _SIMPLE_FIELD.fullmatch(value):
            rendered.append(f"[{value}]")
            fields.add(value.casefold())
        elif _INTEGER.fullmatch(value):
            rendered.append(value)
        else:
            return None
    return f"{rendered[0]} {match['operator']} {rendered[1]}", fields


def _node(node_id: str, kind: str, params: dict, evidence: list[Evidence]) -> DataFlowNode:
    component = _MAPPED_KINDS.get(kind)
    if kind == "filter":
        status = "parcial"
        notes = ["La equivalencia de la expresión SAS no está validada para Qlik DataFlow."]
    elif kind == "read":
        status = "pendiente"
        notes = ["Falta configurar la ubicación de origen en Qlik DataFlow."]
    elif kind == "write":
        status = "pendiente"
        notes = ["Falta configurar la ubicación de destino en Qlik DataFlow."]
    elif kind == "aggregate":
        status = "pendiente"
        notes = ["El tipo de entrada requerido por el agregado no está demostrado."]
    elif kind == "select" and params.get("mode") == "drop":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para enumerar los campos que deben conservarse."]
    elif kind == "rename":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para preservar las columnas no renombradas."]
    elif kind == "select":
        status = "parcial"
        notes = ["La configuración de campos debe validarse en un DataFlow real."]
    else:
        status = "pendiente"
        component = f"Pending:{kind}"
        notes = [f"No hay un mapeo Qlik DataFlow confirmado para {kind}."]

    return DataFlowNode(
        id=node_id,
        kind=component or f"Pending:{kind}",
        params=deepcopy(params),
        status=status,
        notes=notes,
        evidence=list(evidence),
    )


def _derive_nodes(
    node_id: str, params: dict[str, Any], evidence: list[Evidence]
) -> list[DataFlowNode]:
    assignments = params.get("assignments")
    if not isinstance(assignments, list) or not assignments:
        return [_node(node_id, "derive", params, evidence)]

    nodes = []
    for index, assignment in enumerate(assignments, 1):
        assignment_id = f"{node_id}:field:{index}" if len(assignments) > 1 else node_id
        if not isinstance(assignment, dict):
            nodes.append(_pending_derive(assignment_id, {"value": assignment}, evidence))
            continue

        target = assignment.get("target")
        expression = assignment.get("expression")
        translated = _qlik_expression(expression) if isinstance(expression, str) else None
        extra_assignment_params = set(assignment) - {"target", "expression", "origin"}
        supported = (
            isinstance(target, str)
            and _SIMPLE_FIELD.fullmatch(target) is not None
            and translated is not None
            and target.casefold() not in translated[1]
            and not extra_assignment_params
            and not params.get("declared")
            and not params.get("estado")
            and params.get("modo") in {None, "agrega"}
        )
        if not supported:
            nodes.append(_pending_derive(assignment_id, {"assignments": [assignment]}, evidence))
            continue

        nodes.append(
            DataFlowNode(
                id=assignment_id,
                kind="Calculate fields",
                params={
                    "fields": [{"name": target, "expression": translated[0]}],
                    "source_assignment": deepcopy(assignment),
                },
                status="parcial",
                notes=[
                    "Falta el esquema de entrada para confirmar que el campo destino no existe ya.",
                    "La equivalencia de tipos y valores faltantes debe validarse en DataFlow.",
                ],
                evidence=list(evidence),
            )
        )
    return nodes


def _pending_derive(node_id: str, params: dict[str, Any], evidence: list[Evidence]) -> DataFlowNode:
    node = _node(node_id, "derive", params, evidence)
    node.notes = ["No hay un conversor SAS a expresiones Qlik para esta asignación."]
    return node


def _nodes_for(
    operator: Operator,
    input_order: list[str],
    distinct_projection: list[str] | None = None,
    input_schema: list[Column] | None = None,
) -> list[DataFlowNode]:
    steps = operator.params.get("steps")
    if operator.kind != "map":
        if operator.kind in {"select", "rename"}:
            fields = [column.name for column in input_schema] if input_schema else None
            mapped = node_with_schema(
                operator.id, operator.kind, operator.params, operator.evidence, input_order, fields
            )
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "derive":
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
            return _derive_nodes(operator.id, operator.params, operator.evidence)
        if operator.kind == "join":
            mapped = join_node(operator.id, operator.params, operator.evidence, input_order)
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "union":
            mapped = union_node(operator.id, operator.params, operator.evidence, input_order)
            return [mapped or _node(operator.id, operator.kind, operator.params, operator.evidence)]
        if operator.kind == "sort":
            mapped = sort_node(operator.id, operator.params, operator.evidence, input_order)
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
                    operator.id, operator.params, operator.evidence, input_order, input_schema
                )
            ]
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if not isinstance(steps, list) or not steps:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if "branches" in operator.params:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]

    nodes = []
    schema_fields = [column.name for column in input_schema] if input_schema else None
    for index, step in enumerate(steps, 1):
        step_id = f"{operator.id}:step:{index}"
        kind = str(step.get("kind", "unknown"))
        step_params = step.get("params") if isinstance(step.get("params"), dict) else {}
        if kind == "derive":
            if step_params.get("assignments") == [] and set(step_params).issubset(
                {"assignments", "outputs"}
            ):
                continue
            nodes.extend(_derive_nodes(step_id, step_params, operator.evidence))
            schema_fields = None
        elif kind == "join":
            mapped = join_node(
                step_id,
                step_params,
                operator.evidence,
                input_order if index == 1 else [],
            )
            nodes.append(mapped or _node(step_id, kind, step_params, operator.evidence))
            schema_fields = None
        elif kind in {"select", "rename"}:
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
            nodes.append(_node(step_id, kind, step_params, operator.evidence))
            if kind not in {"filter", "sort"}:
                schema_fields = None
    return nodes or [_node(operator.id, operator.kind, operator.params, operator.evidence)]


def map_graph(graph: Graph) -> DataFlowGraph:
    """Representa la IR sin certificar equivalencias ni crear recursos Qlik."""
    distinct_projections = {}
    for op_id in graph.topological():
        operator = graph.operator(op_id)
        if operator.kind != "dedup" or operator.origin != "proc_sql_work":
            continue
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
    for op_id in graph.topological():
        input_order = graph.predecessors(op_id)
        input_schema = graph.operator(input_order[0]).schema if len(input_order) == 1 else None
        by_operator[op_id] = _nodes_for(
            graph.operator(op_id), input_order, distinct_projections.get(op_id), input_schema
        )
    nodes = [node for group in by_operator.values() for node in group]
    edges = []
    for group in by_operator.values():
        edges.extend(
            DataFlowEdge(left.id, right.id, "(interno)")
            for left, right in zip(group, group[1:], strict=False)
        )
    for edge in graph.edges():
        edges.append(
            DataFlowEdge(by_operator[edge.src][-1].id, by_operator[edge.dst][0].id, edge.dataset)
        )
    node_order = {node.id: index for index, node in enumerate(nodes)}
    edges.sort(key=lambda edge: node_order[edge.src])
    return DataFlowGraph(nodes=nodes, edges=edges)
