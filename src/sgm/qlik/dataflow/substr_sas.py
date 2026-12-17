"""Asignación SUBSTR como pseudovariable con posiciones constantes."""

import re

_PATTERN = re.compile(
    r"(?i)substrn\(([A-Za-z_]\w*),1,(\d+)-1\)\s*\|\|\s*"
    r"substrn\('([A-Za-z0-9 ]*)'\s*\|\|\s*repeat\(' ',(\d+)\),1,(\d+)\)\s*\|\|\s*"
    r"substr\(([A-Za-z_]\w*),(\d+)\+(\d+)\)"
)


def substring_assignment(target, expression, declared):
    """Devuelve una expresión para reemplazo de ancho fijo demostrado."""
    if (
        not isinstance(target, str)
        or not isinstance(expression, str)
        or not isinstance(declared, dict)
    ):
        return None
    match = _PATTERN.fullmatch(expression.strip())
    if not match:
        return None
    first, start, value, repeat, width, last, start2, width2 = match.groups()
    start, width = int(start), int(width)
    spec = declared.get(target.casefold())
    if (
        first.casefold() != target.casefold()
        or last.casefold() != target.casefold()
        or int(start2) != start
        or int(width2) != width
        or int(repeat) != width
        or not isinstance(spec, list)
        or len(spec) != 2
        or spec[0] != "String"
        or type(spec[1]) is not int
        or start < 1
        or width < 1
        or start + width - 1 > spec[1]
    ):
        return None
    padded = value[:width].ljust(width)
    return f"Left([{target}], {start - 1}) & '{padded}' & Mid([{target}], {start + width})"
