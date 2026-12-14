"""Mapeos acotados de concatenación SAS para Qlik DataFlow."""

from __future__ import annotations

import re

from sgm.ir.models import Column

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CATS = re.compile(r"(?i)^CATS\s*\(\s*(.*?)\s*\)$")
_PROVEN_SOURCES = {"catalog", "file_header", "derived"}


def cats_expression(
    expression: str, input_schema: list[Column] | None
) -> tuple[str, set[str]] | None:
    """Traduce CATS de 2 a 5 campos si el esquema demuestra que todos son texto."""
    match = _CATS.fullmatch(expression.strip())
    if match is None or not input_schema:
        return None
    fields = [field.strip() for field in match.group(1).split(",")]
    if not 2 <= len(fields) <= 5 or not all(_FIELD.fullmatch(field) for field in fields):
        return None
    columns = {column.name.casefold(): column for column in input_schema}
    for field in fields:
        column = columns.get(field.casefold())
        if (
            column is None
            or column.type is None
            or column.type.casefold() != "string"
            or column.source not in _PROVEN_SOURCES
        ):
            return None
    return " & ".join(f"Trim([{field}])" for field in fields), {
        field.casefold() for field in fields
    }
