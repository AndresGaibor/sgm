"""Funciones SAS acotadas con representación numérica explícita."""

from __future__ import annotations

import re

# Delimitadores ASCII de SCAN sin modificadores, según LE functions reference p. 1507.


def special_expression(expression: str) -> tuple[str, set[str]] | None:
    """Traduce formas de campo simple; tipos y codificación requieren validación."""
    length = re.fullmatch(r"(?i)LENGTHC\s*\(\s*([A-Za-z_]\w*)\s*\)", expression)
    if length:
        field = length[1]
        return f"Len([{field}])", {field.casefold()}
    comparison = re.fullmatch(
        r"\s*\(?\s*([A-Za-z_][A-Za-z0-9_]*)\s*(<=|>=|<>|=|<|>)\s*"
        r"([+-]?\d+(?:\.\d+)?)\s*\)?\s*", expression
    )
    if comparison:
        field, operator, literal = comparison.groups()
        missing_result = int(operator in {"<", "<=", "<>"})
        return (
            f"If(IsNull([{field}]), {missing_result}, If([{field}] {operator} {literal}, 1, 0))",
            {field.casefold()},
        )
    scan = re.fullmatch(
        r"(?i)SCAN\s*\(\s*([A-Za-z_]\w*)\s*,\s*([1-9]\d{0,3})\s*\)", expression
    )
    if scan:
        field, count = scan.groups()
        # Chr evita expansión de macros de Qlik en el patrón.
        delimiters = " !$%&()*+,-./;<^|"
        normalized = f"[{field}]"
        for char in delimiters[1:]:
            normalized = f"Replace({normalized}, Chr({ord(char)}), ' ')"
        trimmed = f"Trim(ReplaceRegEx({normalized}, ' +', ' '))"
        token = f"SubField({trimmed}, ' ', {count})"
        return f"If(IsNull({token}), ' ', {token})", {field.casefold()}

    datepart = re.fullmatch(r"(?i)DATEPART\s*\(\s*([A-Za-z_]\w*)\s*\)", expression)
    if datepart:
        field = datepart[1]
        return f"Floor([{field}] / 86400)", {field.casefold()}

    missing = re.fullmatch(r"(?i)MISSING\s*\(\s*([A-Za-z_]\w*)\s*\)", expression)
    if missing:
        field = missing[1]
        return (
            f"If(IsNull([{field}]) or Len(Trim([{field}])) = 0, 1, 0)",
            {field.casefold()},
        )
    numeric_input = re.fullmatch(
        r"(?i)INPUT\s*\(\s*(?:LEFT\s*\(\s*([A-Za-z_]\w*)\s*\)|([A-Za-z_]\w*))"
        r"\s*,\s*(\d{1,2})\.(\d{1,2})\s*\)",
        expression,
    )
    if numeric_input:
        left_field, plain_field, width, decimals = numeric_input.groups()
        field, width, decimals = left_field or plain_field, int(width), int(decimals)
        if 1 <= width <= 32 and 1 <= decimals <= min(width, 31):
            reference = f"LTrim([{field}])" if left_field else f"[{field}]"
            value = f"Trim(Left({reference}, {width}))"
            number = f"Num#({value}, '#.############', '.', '')"
            scaled = f"{number} / (10 ^ {decimals})"
            return (
                f"If(Index({value}, '.') > 0, {number}, {scaled})",
                {field.casefold()},
            )
    return None
