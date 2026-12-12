"""Mapeos de conteo numérico fila a fila para Qlik DataFlow."""

from __future__ import annotations

import re

_COUNTS = re.compile(
    r"(?i)(?P<function>N|NMISS)\s*\(\s*"
    r"(?P<fields>[A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*){0,2})\s*\)"
)


def numeric_count_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce N/NMISS con una a tres referencias simples y guarda NULL."""
    match = _COUNTS.fullmatch(expression)
    if match is None:
        return None

    is_missing_count = match.group("function").upper() == "NMISS"
    missing_value, present_value = (1, 0) if is_missing_count else (0, 1)
    fields = [field.strip() for field in match.group("fields").split(",")]
    terms = [
        f"If(IsNull([{field}]), {missing_value}, {present_value})"
        for field in fields
    ]
    return " + ".join(terms), {field.casefold() for field in fields}
