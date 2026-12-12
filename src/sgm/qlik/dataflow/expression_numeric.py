"""Mapeos numéricos simples de expresiones Qlik DataFlow."""

from __future__ import annotations

import re

_INT = re.compile(r"(?i)INT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)")


def int_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce INT de campo simple conservando truncamiento y fuzz SAS."""
    match = _INT.fullmatch(expression)
    if match is None:
        return None
    field = match.group(1)
    value = f"[{field}]"
    nearest = f"Round({value})"
    return (
        f"If(Fabs({value} - {nearest}) <= 0.000000000001, {nearest}, "
        f"If({value} >= 0, Floor({value}), Ceil({value})))",
        {field.casefold()},
    )
