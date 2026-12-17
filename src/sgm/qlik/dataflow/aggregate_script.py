"""Subconjuntos de agregación SQL emitidos como Qlik Script."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Column, Evidence
from sgm.qlik.dataflow.models import DataFlowNode

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_AGGREGATE = re.compile(r"(?i)^(SUM|AVG|MEAN|MIN|MAX)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)$")
_COUNT_STAR = re.compile(r"(?i)^COUNT\s*\(\s*\*\s*\)$")
_SCRIPT_FUNCTIONS = {"SUM": "Sum", "AVG": "Avg", "MEAN": "Avg", "MIN": "Min", "MAX": "Max"}
_NUMERIC_TYPES = {"integer", "long", "double", "bigdecimal"}
_GROUP_TYPES = _NUMERIC_TYPES | {"string", "date", "boolean"}


def count_star_script_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    input_schema: list[Column] | None,
    input_kind: str | None,
    aggregations: object,
) -> DataFlowNode:
    """Emite COUNT(*) como Count(1) desde fuente directa o filtro mapeado."""
    if input_kind not in {"read", "read_file", "filter"}:
        return _pending(
            node_id,
            params,
            evidence,
            "COUNT(*) con Qlik Script requiere fuente directa o Filter mapeado; otros "
            "procesadores requieren confirmar su tabla Resident.",
        )
    if params.get("pendiente"):
        return _pending(
            node_id, params, evidence, "El agregado requiere remezcla SAS no soportada."
        )
    if not isinstance(aggregations, list) or not aggregations:
        return _pending(node_id, params, evidence, "La IR no declara agregaciones para COUNT(*).")
    star_items = [
        item
        for item in aggregations
        if isinstance(item, dict)
        and isinstance(item.get("expression"), str)
        and _COUNT_STAR.fullmatch(item["expression"].strip())
    ]
    if len(star_items) != 1:
        return _pending(node_id, params, evidence, "Se requiere una única expresión COUNT(*).")
    star_item = star_items[0]
    star_alias = star_item.get("alias")
    groups = params.get("group_by")
    outputs = params.get("group_outputs", [])
    if (
        not isinstance(star_alias, str)
        or not _SIMPLE_FIELD.fullmatch(star_alias)
        or not isinstance(groups, list)
        or not all(isinstance(name, str) and _SIMPLE_FIELD.fullmatch(name) for name in groups)
        or len({name.casefold() for name in groups}) != len(groups)
        or not isinstance(outputs, list)
        or len(outputs) != len(groups)
    ):
        return _pending(node_id, params, evidence, "COUNT(*) requiere claves de grupo simples.")
    for name, output in zip(groups, outputs, strict=True):
        if (
            not isinstance(output, dict)
            or not isinstance(output.get("expression"), str)
            or output["expression"].casefold() != name.casefold()
            or not isinstance(output.get("alias"), str)
            or output["alias"].casefold() != name.casefold()
        ):
            return _pending(
                node_id,
                params,
                evidence,
                "Qlik Script solo conserva claves de grupo sin renombrar.",
            )
    group_names = {name.casefold() for name in groups}
    if star_alias.casefold() in group_names:
        return _pending(node_id, params, evidence, "El alias COUNT(*) duplica una clave de grupo.")
    schema = _schema(input_schema)
    if input_schema and schema is None:
        return _pending(node_id, params, evidence, "El esquema de entrada tiene nombres ambiguos.")

    rendered: list[tuple[str, str]] = [(star_alias, "Count(1)")]
    aliases = set(group_names) | {star_alias.casefold()}
    for aggregation in aggregations:
        if aggregation is star_item:
            continue
        expression = aggregation.get("expression") if isinstance(aggregation, dict) else None
        alias = aggregation.get("alias") if isinstance(aggregation, dict) else None
        match = _AGGREGATE.fullmatch(expression) if isinstance(expression, str) else None
        if not match or not isinstance(alias, str) or not _SIMPLE_FIELD.fullmatch(alias):
            return _pending(
                node_id,
                params,
                evidence,
                "COUNT(*) solo se combina con SUM, AVG, MEAN, MIN o MAX simples.",
            )
        if schema is None:
            return _pending(
                node_id,
                params,
                evidence,
                "Los agregados combinados con COUNT(*) requieren tipos de entrada demostrados.",
            )
        field_name = match.group(2)
        if not _typed_as(schema.get(field_name.casefold()), _NUMERIC_TYPES):
            return _pending(
                node_id,
                params,
                evidence,
                f"COUNT(*) combinado requiere tipo numérico demostrado para {field_name}.",
            )
        if alias.casefold() in aliases:
            return _pending(node_id, params, evidence, "Los alias del agregado deben ser únicos.")
        aliases.add(alias.casefold())
        function = _SCRIPT_FUNCTIONS[match.group(1).upper()]
        rendered.append((alias, f"{function}([{field_name}])"))
    if len(aggregations) > 1:
        if schema is None:
            return _pending(
                node_id,
                params,
                evidence,
                "Los agregados combinados con COUNT(*) requieren esquema de entrada tipado.",
            )
        if any(not _typed_as(schema.get(name.casefold()), _GROUP_TYPES) for name in groups):
            return _pending(
                node_id,
                params,
                evidence,
                "Las claves de grupo combinadas requieren tipos demostrados.",
            )
    output_order = params.get("output_order")
    expected = [*groups, *[name for name, _ in rendered]]
    if not _same_order(output_order, expected):
        return _pending(
            node_id, params, evidence, "El orden declarado no coincide con grupos y agregados."
        )
    return _script_node(node_id, input_order, groups, rendered, output_order, evidence)


def scalar_aggregate_script_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    input_schema: list[Column] | None,
    input_kind: str | None,
    aggregations: object,
) -> DataFlowNode:
    """Emite agregados escalares numéricos desde fuente directa o Filter mapeado."""
    if input_kind not in {"read", "read_file", "filter"}:
        return _pending(
            node_id,
            params,
            evidence,
            "El agregado escalar Qlik Script requiere fuente directa o un Filter mapeado.",
        )
    if params.get("pendiente"):
        return _pending(
            node_id, params, evidence, "El agregado requiere remezcla SAS no soportada."
        )
    schema = _schema(input_schema)
    if schema is None:
        return _pending(
            node_id, params, evidence, "El agregado escalar requiere esquema tipado y no ambiguo."
        )
    if not isinstance(aggregations, list) or not aggregations:
        return _pending(node_id, params, evidence, "La IR no declara agregados escalares.")
    rendered: list[tuple[str, str]] = []
    aliases: set[str] = set()
    for item in aggregations:
        expression = item.get("expression") if isinstance(item, dict) else None
        alias = item.get("alias") if isinstance(item, dict) else None
        match = _AGGREGATE.fullmatch(expression) if isinstance(expression, str) else None
        if not match or not isinstance(alias, str) or not _SIMPLE_FIELD.fullmatch(alias):
            return _pending(
                node_id,
                params,
                evidence,
                "Solo se mapean SUM, AVG, MEAN, MIN o MAX escalares con alias simple.",
            )
        field_name = match.group(2)
        if not _typed_as(schema.get(field_name.casefold()), _NUMERIC_TYPES):
            return _pending(
                node_id, params, evidence, f"Falta un tipo numérico demostrado para {field_name}."
            )
        if alias.casefold() in aliases:
            return _pending(node_id, params, evidence, "Los alias del agregado deben ser únicos.")
        aliases.add(alias.casefold())
        function = _SCRIPT_FUNCTIONS[match.group(1).upper()]
        rendered.append((alias, f"{function}([{field_name}])"))
    output_order = params.get("output_order")
    if not _same_order(output_order, [alias for alias, _ in rendered]):
        return _pending(
            node_id, params, evidence, "El orden declarado no coincide con los agregados."
        )
    return _script_node(node_id, input_order, [], rendered, output_order, evidence)


def _script_node(
    node_id: str,
    input_order: list[str],
    groups: list[str],
    rendered: list[tuple[str, str]],
    output_order: list[str],
    evidence: list[Evidence],
) -> DataFlowNode:
    by_group = {name.casefold(): name for name in groups}
    by_alias = {alias.casefold(): (alias, expression) for alias, expression in rendered}
    fields = []
    for name in output_order:
        folded = name.casefold()
        if folded in by_group:
            fields.append(f"    [{by_group[folded]}]")
        else:
            alias, expression = by_alias[folded]
            fields.append(f"    {expression} as [{alias}]")
    fields_text = ",\n".join(fields)
    group_by = f"Group By {', '.join(f'[{name}]' for name in groups)};\n" if groups else ""
    source_table = f"LOCAL_ONLY_{input_order[0]}"
    output_table = f"LOCAL_ONLY_{node_id}"
    script = (
        f"{output_table}:\nNoConcatenate\nLOAD\n{fields_text}\n"
        f"Resident [{source_table}]\n{group_by}Drop Table [{source_table}];"
    )
    return DataFlowNode(
        id=node_id,
        kind="Script",
        params={"script": script, "input_order": list(input_order)},
        status="parcial",
        notes=[
            "El script Qlik sigue pendiente de validar missing/NULL SAS, precisión "
            "y tipos de salida.",
            "Resident requiere comprobar los nombres de tabla en un flujo Qlik real.",
        ],
        evidence=list(evidence),
    )


def _schema(columns: list[Column] | None) -> dict[str, Column] | None:
    if not columns or len({column.name.casefold() for column in columns}) != len(columns):
        return None
    return {column.name.casefold(): column for column in columns}


def _typed_as(column: Column | None, allowed: set[str]) -> bool:
    return bool(
        column
        and column.source in {"catalog", "file_header", "derived"}
        and column.type
        and column.type.casefold() in allowed
    )


def _same_order(actual: object, expected: list[str]) -> bool:
    return bool(
        isinstance(actual, list)
        and all(isinstance(name, str) for name in actual)
        and [name.casefold() for name in actual] == [name.casefold() for name in expected]
    )


def _pending(
    node_id: str, params: dict[str, Any], evidence: list[Evidence], reason: str
) -> DataFlowNode:
    return DataFlowNode(
        id=node_id,
        kind="Pending:aggregate",
        params=deepcopy(params),
        status="pendiente",
        notes=[reason],
        evidence=list(evidence),
    )
