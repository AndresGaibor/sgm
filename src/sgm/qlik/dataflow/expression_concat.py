"""Mapeos acotados de concatenación SAS para Qlik DataFlow."""

from __future__ import annotations

import re

from sgm.ir.models import Column

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CONCAT = re.compile(r"(?i)^(CAT|CATS|CATT|CATX)\s*\(\s*(.*?)\s*\)$")
_PROVEN_SOURCES = {"catalog", "file_header", "derived"}


def cats_expression(
    expression: str, input_schema: list[Column] | None
) -> tuple[str, set[str]] | None:
    """Traduce concatenaciones de campos de texto con tipos demostrados."""
    match = _CONCAT.fullmatch(expression.strip())
    if match is None or not input_schema:
        return None
    function, arguments = match.groups()
    fields = [field.strip() for field in arguments.split(",")]
    delimiter = None
    if function.upper() == "CATX":
        # Una coma literal también se admite como delimitador.
        literal = re.match(r"^\s*(['\"])([,.;:/|_-]{1,8})\1\s*,", arguments)
        if literal is None:
            return None
        delimiter = literal.group(2)
        fields = [field.strip() for field in arguments[literal.end() :].split(",")]
    if not (2 if function.upper() == "CATX" else 1) <= len(fields) <= 5 or not all(
        _FIELD.fullmatch(field) for field in fields
    ):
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
    if function.upper() == "CAT":
        rendered = " & ".join(f"[{field}]" for field in fields)
    elif function.upper() == "CATT":
        rendered = " & ".join(f"RTrim([{field}])" for field in fields)
    elif delimiter is None:
        rendered = " & ".join(f"Trim([{field}])" for field in fields)
    else:
        parts = []
        previous = []
        for field in fields:
            value = f"If(IsNull([{field}]), '', Trim([{field}]))"
            if previous:
                exists = " or ".join(f"Len({item}) > 0" for item in previous)
                parts.append(f"If(Len({value}) > 0 and ({exists}), '{delimiter}', '')")
            parts.append(value)
            previous.append(value)
        rendered = " & ".join(parts)
    return rendered, {field.casefold() for field in fields}
