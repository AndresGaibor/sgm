"""Mapeos acotados de sustituciones de caracteres para Qlik DataFlow."""

from __future__ import annotations

import re

_FIELD = r"[A-Za-z_][A-Za-z0-9_]*"
_TRANSLATE = re.compile(
    rf"(?i)TRANSLATE\s*\(\s*(?P<field>{_FIELD})\s*,\s*"
    r"(?P<to_quote>['\"])(?P<to>[A-Za-z]+)(?P=to_quote)\s*,\s*"
    r"(?P<from_quote>['\"])(?P<from>[A-Za-z]+)(?P=from_quote)\s*\)"
)


def replacement_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce TRANWRD y el subconjunto no solapado de TRANSLATE."""
    tranwrd = re.fullmatch(
        rf"(?i)TRANWRD\s*\(\s*(?P<field>{_FIELD})\s*,\s*"
        r"(?P<target_quote>['\"])(?P<target>[^'\"]+)(?P=target_quote)\s*,\s*"
        r"(?P<replacement_quote>['\"])(?P<replacement>[^'\"]+)"
        r"(?P=replacement_quote)\s*\)",
        expression,
    )
    if tranwrd is not None:
        field, target, replacement = tranwrd.group("field", "target", "replacement")
        if all(value.isascii() and value.isprintable() for value in (target, replacement)):
            return f"Replace([{field}], '{target}', '{replacement}')", {field.casefold()}

    translated = _TRANSLATE.fullmatch(expression)
    if translated is None:
        return None
    field, to_chars, from_chars = translated.group("field", "to", "from")
    if len(to_chars) != len(from_chars) or len(set(from_chars)) != len(from_chars):
        return None
    if set(to_chars) & set(from_chars):
        return None

    result = f"[{field}]"
    for source, target in reversed(list(zip(from_chars, to_chars, strict=True))):
        result = f"Replace({result}, '{source}', '{target}')"
    return result, {field.casefold()}
