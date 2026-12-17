"""Agregados SQL simples mediante Qlik Script, con tratamiento explícito de missing."""

from __future__ import annotations

import re

from sgm.ir.models import Column, Evidence
from sgm.qlik.dataflow.aggregate_script import _script_node
from sgm.qlik.dataflow.models import DataFlowNode

_FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CALL = re.compile(
    r"(?i)(SUM|AVG|MEAN|MIN|MAX|COUNT)\s*\(\s*(DISTINCT\s+)?([A-Za-z_][A-Za-z0-9_]*|\*)\s*\)"
)
_FUNCTION = {"SUM": "Sum", "AVG": "Avg", "MEAN": "Avg", "MIN": "Min", "MAX": "Max"}
_NUMERIC = {"integer", "long", "double", "bigdecimal"}


def sql_aggregate_candidate(
    node_id: str, params: dict, evidence: list[Evidence], input_order: list[str],
    schema: list[Column] | None, input_kind: str | None,
) -> DataFlowNode | None:
    """Acepta solo claves y llamadas simples sin remezcla ni alias ambiguos."""
    if (
        input_kind not in {"read", "read_file", "filter", "map", "join", "derive", "aggregate"}
        or len(input_order) != 1
    ):
        return None
    groups, outputs, items = params.get("group_by"), params.get("group_outputs", []), params.get(
        "aggregations"
    )
    order = params.get("output_order")
    if (
        isinstance(groups, list) and groups and not outputs and isinstance(order, list)
        and order[:len(groups)] == groups
    ):
        outputs = [{"expression": group, "alias": group} for group in groups]
    if (
        params.get("pendiente") or not isinstance(groups, list)
        or not all(isinstance(g, str) and _FIELD.fullmatch(g) for g in groups)
        or len({g.casefold() for g in groups}) != len(groups)
        or not isinstance(outputs, list) or len(outputs) != len(groups)
        or not isinstance(items, list) or not items
    ):
        return None
    for group, output in zip(groups, outputs, strict=True):
        if not isinstance(output, dict) or any(
            not isinstance(output.get(key), str) or output[key].casefold() != group.casefold()
            for key in ("expression", "alias")
        ):
            return None
    columns = {}
    for column in schema or []:
        key = column.name.casefold()
        if key in columns:
            return None
        columns[key] = column
    numeric = set()
    for item in items:
        expression = item.get("expression") if isinstance(item, dict) else None
        match = _CALL.fullmatch(expression.strip()) if isinstance(expression, str) else None
        if match and match[1].upper() in {"SUM", "AVG", "MEAN"} and not match[2]:
            numeric.add(match[3].casefold())
    rendered = []
    used = {g.casefold() for g in groups}
    for item in items:
        expression = item.get("expression") if isinstance(item, dict) else None
        alias = item.get("alias") if isinstance(item, dict) else None
        match = _CALL.fullmatch(expression.strip()) if isinstance(expression, str) else None
        if not match or not isinstance(alias, str) or not _FIELD.fullmatch(alias):
            return None
        if alias.casefold() in used:
            return None
        used.add(alias.casefold())
        function, distinct, field = match.groups()
        function = function.upper()
        if function == "COUNT":
            if field == "*":
                if distinct:
                    return None
                value = "Count(1)"
            else:
                ref = f"[{field}]"
                # SAS omite missing numéricos y cadenas enteramente blancas.
                nonmissing = f"If(Not IsNull({ref}) and Len(Trim({ref})) > 0, {ref})"
                value = f"Count({'DISTINCT ' if distinct else ''}{nonmissing})"
        else:
            if field == "*" or distinct:
                return None
            column = columns.get(field.casefold())
            typed = (
                column and column.source in {"catalog", "file_header", "derived"}
                and (column.type or "").casefold() in _NUMERIC
            )
            # SUM/AVG demuestran la exigencia numérica de la misma columna en SQL.
            if not typed and field.casefold() not in numeric:
                return None
            value = f"{_FUNCTION[function]}([{field}])"
        rendered.append((alias, value))
    order = params.get("output_order")
    expected = [*groups, *(alias for alias, _ in rendered)]
    if not isinstance(order, list) or [str(x).casefold() for x in order] != [
        x.casefold() for x in expected
    ]:
        return None
    node = _script_node(node_id, input_order, groups, rendered, order, evidence)
    node.notes.append(
        "COUNT(campo) excluye NULL y texto blanco; validar la representación de missing SAS, "
        "tipos, precisión y tabla Resident en el tenant."
    )
    return node
