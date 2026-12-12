"""Mapeos de extremos numéricos por fila para Qlik DataFlow."""

from __future__ import annotations

import re

_EXTREME = re.compile(
    r"(?i)(?P<function>MIN|MAX)\s*\(\s*"
    r"(?P<fields>[A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*){1,2})\s*\)"
)


def extrema_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce MIN/MAX de dos o tres campos con guardas explícitas de NULL."""
    match = _EXTREME.fullmatch(expression)
    if match is None:
        return None

    fields = [field.strip() for field in match.group("fields").split(",")]
    comparator = "<=" if match.group("function").upper() == "MIN" else ">="
    result = f"[{fields[0]}]"
    for field in fields[1:]:
        candidate = f"[{field}]"
        previous = result
        result = (
            f"If(IsNull({previous}), If(IsNull({candidate}), Null(), {candidate}), "
            f"If(IsNull({candidate}), {previous}, "
            f"If({previous} {comparator} {candidate}, {previous}, {candidate})))"
        )
    return result, {field.casefold() for field in fields}
