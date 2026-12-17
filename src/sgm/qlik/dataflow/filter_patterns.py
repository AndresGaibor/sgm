"""Predicados SAS simples para filtros Qlik, con representación parcial."""

from __future__ import annotations

import re

from sgm.qlik.dataflow.conditionals import (
    _split_boolean,
    _strip_outer_parentheses,
    dataflow_filter_configuration,
)
from sgm.qlik.dataflow.filter_lists import list_filter_configuration

_FIELD = r"[A-Za-z_][A-Za-z0-9_]*"
_LIKE = re.compile(rf"""(?is)^({_FIELD})\s+(NOT\s+)?LIKE\s+('(?:[^']|'')*'|"(?:[^"]|"")*")$""")
_MISSING = re.compile(rf"(?i)^({_FIELD})\s+IS\s+(NOT\s+)?(?:MISSING|NULL)$")
_FUNCTION = re.compile(rf"(?i)^(NOT\s+)?MISSING\s*\(\s*({_FIELD})\s*\)$")


def pattern_configuration(expression: str) -> dict | None:
    """Usa operadores observados en exportaciones locales; missing requiere validar el conector."""
    value = expression.strip()
    missing = _MISSING.fullmatch(value)
    function = _FUNCTION.fullmatch(value)
    if missing or function:
        if missing:
            field, negated = missing.groups()
        else:
            negated, field = function.groups()
        return _configuration(field, "IS_NOT_NULL" if negated else "IS_NULL", "")
    match = _LIKE.fullmatch(value)
    if not match or match.group(2):
        return None
    field, negated, quoted = match.groups()
    quote = quoted[0]
    literal = quoted[1:-1].replace(quote * 2, quote)
    if not literal or len(literal) > 200 or "\\" in literal:
        return None
    pattern = "".join(".*" if c == "%" else "." if c == "_" else re.escape(c) for c in literal)
    return _configuration(field, "MATCH_REGEX", f"^{pattern}$")


def extended_filter_configuration(expression: str) -> dict | None:
    """Combina predicados solo cuando toda la expresión es una lista plana."""
    value = _strip_outer_parentheses(expression)
    direct = (
        pattern_configuration(value)
        or list_filter_configuration(value)
        or dataflow_filter_configuration(value)
    )
    if direct:
        return direct
    for operator, logical in (("and", "ALL"), ("or", "ANY")):
        parts = _split_boolean(value, operator)
        if len(parts) < 2:
            continue
        filters = []
        for part in parts:
            config = (
                pattern_configuration(_strip_outer_parentheses(part))
                or list_filter_configuration(_strip_outer_parentheses(part))
                or dataflow_filter_configuration(part)
            )
            if not config or (len(config["filters"]) > 1 and config["logicalOpType"] != logical):
                return None
            filters.extend(config["filters"])
        return {"logicalOpType": logical, "filters": filters}
    return None


def _configuration(field: str, operator: str, value: str) -> dict:
    return {
        "logicalOpType": "ALL",
        "filters": [
            {
                "columnName": field,
                "function": "EMPTY",
                "operator": operator,
                "compareWith": "VALUE",
                "value": value,
                "columnToCompareWith": "",
            }
        ],
    }
