"""Listas IN y rangos BETWEEN simples para filtros DataFlow."""

from __future__ import annotations

import re

from sgm.qlik.dataflow.conditionals import dataflow_filter_configuration

_FIELD = r"[A-Za-z_][A-Za-z0-9_]*"
_LITERAL = r"""(?:'(?:[^']|'')*'|"(?:[^"]|"")*"|-?\d+(?:\.\d+)?)"""
_IN = re.compile(rf"(?is)^({_FIELD})\s+IN\s*\((.*)\)$")
_BETWEEN = re.compile(rf"(?is)^({_FIELD})\s+BETWEEN\s+({_LITERAL})\s+AND\s+({_LITERAL})$")


def list_filter_configuration(expression: str) -> dict | None:
    """Expande listas de literales y rangos inclusivos sin interpretar expresiones."""
    value = expression.strip()
    between = _BETWEEN.fullmatch(value)
    if between:
        field, low, high = between.groups()
        if low[0] in "'\"" and high[0] != low[0] or (
            low[0] not in "'\"" and high[0] in "'\""
        ):
            return None
        return dataflow_filter_configuration(f"{field} >= {low} and {field} <= {high}")
    membership = _IN.fullmatch(value)
    if not membership:
        return None
    field, raw = membership.groups()
    if not re.fullmatch(rf"\s*{_LITERAL}(?:\s*,\s*{_LITERAL}){{0,19}}\s*", raw):
        return None
    literals = re.findall(_LITERAL, raw)
    if len({literal[0] if literal[0] in "'\"" else "number" for literal in literals}) != 1:
        return None
    filters = []
    for literal in literals:
        config = dataflow_filter_configuration(f"{field} = {literal}")
        if config is None:
            return None
        filters.extend(config["filters"])
    return {"logicalOpType": "ANY", "filters": filters}
