"""Condiciones booleanas mixtas como cálculo, filtro y eliminación auxiliar."""

from __future__ import annotations

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.conditionals import _split_boolean, _strip_outer_parentheses
from sgm.qlik.dataflow.filter_patterns import extended_filter_configuration
from sgm.qlik.dataflow.models import DataFlowNode

_COMPARISON = re.compile(
    r"""^([A-Za-z_][A-Za-z0-9_]*)\s*(<>|<=|>=|=|<|>)\s*"""
    r"""('(?:[^']|'')*'|"(?:""|[^"])*"|-?\d+(?:\.\d+)?)$"""
)
_BETWEEN = re.compile(
    r"(?i)\b([A-Za-z_]\w*\s+BETWEEN\s+-?\d+(?:\.\d+)?)\s+AND\s+"
    r"(-?\d+(?:\.\d+)?)"
)


def _parts(value: str, operator: str) -> list[str]:
    protected = _BETWEEN.sub(lambda m: f"{m[1]} __SGM_RANGE_AND__ {m[2]}", value)
    return [
        part.replace("__SGM_RANGE_AND__", "AND") for part in _split_boolean(protected, operator)
    ]


def _render(expression: str, depth: int = 0) -> str | None:
    if depth > 8:
        return None
    value = _strip_outer_parentheses(expression)
    between = re.fullmatch(
        r"(?i)([A-Za-z_]\w*)\s+BETWEEN\s+(-?\d+(?:\.\d+)?)\s+AND\s+(-?\d+(?:\.\d+)?)",
        value,
    )
    if between:
        field, low, high = between.groups()
        return f"([{field}] >= {low} AND [{field}] <= {high})"
    for operator in ("or", "and"):
        parts = _parts(value, operator)
        if len(parts) > 1:
            children = [_render(part, depth + 1) for part in parts]
            if not all(children):
                return None
            return f"({f' {operator.upper()} '.join(children)})"
    prefix = re.fullmatch(
        r"(?i)([A-Za-z_]\w*)\s+LIKE\s+'([A-Za-z0-9 ]{1,40})%'", value
    )
    if prefix:
        field, literal = prefix.groups()
        return f"(Left([{field}], {len(literal)}) = '{literal}')"
    match = _COMPARISON.fullmatch(value)
    if not match:
        return None
    field, operator, literal = match.groups()
    if literal[0] in "'\"":
        quote = literal[0]
        content = literal[1:-1].replace(quote * 2, quote)
        if not content or not re.fullmatch(r"[\w ./-]+", content):
            return None
        literal = f"'{content}'"
    return f"([{field}] {operator} {literal})"


def boolean_filter_nodes(
    node_id: str, expression: object, evidence: list[Evidence]
) -> list[DataFlowNode] | None:
    """Solo amplía filtros mixtos que no caben en una configuración plana."""
    if not isinstance(expression, str) or extended_filter_configuration(expression):
        return None
    rendered = _render(expression)
    if rendered is None or (
        not (" AND " in rendered and " OR " in rendered) and "Left(" not in rendered
    ):
        return None
    auxiliary = "SGM_FILTER_" + re.sub(r"[^A-Za-z0-9_]", "_", node_id)
    return [
        DataFlowNode(
            node_id + ":calculate", "Calculate fields",
            {"fields": [{"name": auxiliary, "expression": f"If({rendered}, 1, 0)"}]},
            "parcial", ["Validar missing/NULL y ausencia del campo auxiliar en la fuente."],
            list(evidence),
        ),
        DataFlowNode(
            node_id + ":filter", "Filter", {"expression": f"{auxiliary} = 1"},
            "parcial", ["Filtro del resultado booleano calculado."], list(evidence),
        ),
        DataFlowNode(
            node_id + ":remove", "Remove fields", {"names": [auxiliary]},
            "parcial", ["Elimina el campo auxiliar."], list(evidence),
        ),
    ]
