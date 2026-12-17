"""Mapeo del componente `Filter` al sobre local `.dfw`."""

from __future__ import annotations

import re
from typing import Any

from sgm.qlik.dataflow.models import DataFlowNode

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_FILTER = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*(=|<>|<=|>=|<|>)\s*('(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|-?\d+(?:\.\d+)?)$"
)
_FILTER_OPERATORS = {
    "=": "EQUAL",
    "<>": "NOT_EQUAL",
    "<": "LOWER",
    "<=": "LOWER_OR_EQUAL",
    ">": "GREATER",
    ">=": "GREATER_OR_EQUAL",
}


def filter_component(node: DataFlowNode) -> tuple[str, dict[str, Any]]:
    """Valida y configura un filtro simple o una lista explícita ALL/ANY."""
    params = node.params
    filter_config = params.get("filter_config")
    if filter_config is not None:
        filters = filter_config.get("filters") if isinstance(filter_config, dict) else None
        logical = filter_config.get("logicalOpType") if isinstance(filter_config, dict) else None
        operators = set(_FILTER_OPERATORS.values()) | {"IS_NULL", "IS_NOT_NULL", "MATCH_REGEX"}
        if not (
            logical in {"ALL", "ANY"}
            and isinstance(filters, list)
            and bool(filters)
            and all(
                isinstance(item, dict)
                and _FIELD.fullmatch(str(item.get("columnName", "")))
                and item.get("function") == "EMPTY"
                and item.get("operator") in operators
                and item.get("compareWith") == "VALUE"
                and isinstance(item.get("value"), str)
                and (item.get("value") or item.get("operator") in {"IS_NULL", "IS_NOT_NULL"})
                and item.get("columnToCompareWith") == ""
                for item in filters
            )
        ):
            raise ValueError(
                f"Nodo {node.id} ({node.kind}): "
                "Filter de rama requiere comparaciones simples ALL/ANY."
            )
        return "filter", {**filter_config, "$state": "CONFIGURED"}

    expression = params.get("expression")
    match = _FILTER.fullmatch(expression.strip()) if isinstance(expression, str) else None
    if match is None:
        raise ValueError(
            f"Nodo {node.id} ({node.kind}): "
            "Filter acepta solo campo operador literal simple."
        )
    field, operator, value = match.groups()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        quote = value[0]
        value = value[1:-1].replace(quote * 2, quote)
    return "filter", {
        "filters": [
            {
                "columnName": field,
                "function": "EMPTY",
                "operator": _FILTER_OPERATORS[operator],
                "compareWith": "VALUE",
                "value": value,
                "columnToCompareWith": "",
            }
        ],
        "logicalOpType": "ALL",
        "$state": "CONFIGURED",
    }
