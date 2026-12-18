"""Expresiones condicionales acotadas para Qlik DataFlow."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from sgm.qlik.dataflow.expressions import (
    _SIGNED_INTEGER,
    _qlik_expression,
    _qlik_text_literal,
)

_COMPARISON = re.compile(
    r"([A-Za-z_][A-Za-z0-9_]*)\s*(>=|<=|>|<|=)\s*([+-]?\d+)"
)
_CHARACTER_IN = re.compile(
    r"(?i)([A-Za-z_][A-Za-z0-9_]*)\s+(not\s+)?in\s*\(\s*"
    r"(['\"][^,'\"]+['\"](?:\s*,\s*['\"][^,'\"]+['\"]){0,4})\s*\)"
)
_DATAFLOW_FILTER = re.compile(
    r'''(?i)^([A-Za-z_][A-Za-z0-9_]*)\s*(<>|<=|>=|=|<|>)\s*'''
    r'''("(?:[^"]|"")*"|'(?:[^']|'')*'|-?\d+(?:\.\d+)?)$'''
)
_DATAFLOW_FILTER_OPERATORS = {
    "=": "EQUAL",
    "<>": "NOT_EQUAL",
    "<": "LOWER",
    "<=": "LOWER_OR_EQUAL",
    ">": "GREATER",
    ">=": "GREATER_OR_EQUAL",
}
_NEGATED_FILTER_OPERATORS = {
    "=": "<>",
    "<>": "=",
    "<": ">=",
    "<=": ">",
    ">": "<=",
    ">=": "<",
}


def _strip_outer_parentheses(expression: str) -> str:
    value = expression.strip()
    while value.startswith("(") and value.endswith(")"):
        depth = 0
        quote = None
        wraps = True
        index = 0
        while index < len(value):
            character = value[index]
            if quote:
                if character == quote:
                    if index + 1 < len(value) and value[index + 1] == quote:
                        index += 2
                        continue
                    quote = None
            elif character in "'\"":
                quote = character
            elif character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0 and index != len(value) - 1:
                    wraps = False
                    break
            index += 1
        if not wraps or depth != 0 or quote:
            break
        value = value[1:-1].strip()
    return value


def _split_boolean(expression: str, operator: str) -> list[str]:
    depth = 0
    quote = None
    positions = []
    index = 0
    while index < len(expression):
        character = expression[index]
        if quote:
            if character == quote:
                if index + 1 < len(expression) and expression[index + 1] == quote:
                    index += 2
                    continue
                quote = None
        elif character in "'\"":
            quote = character
        elif character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                return [expression]
        elif depth == 0 and expression[index : index + len(operator)].casefold() == operator:
            before = expression[index - 1] if index else " "
            after_index = index + len(operator)
            after = expression[after_index] if after_index < len(expression) else " "
            if not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_"):
                positions.append(index)
                index += len(operator)
                continue
        index += 1
    if depth or quote or not positions:
        return [expression]
    parts = []
    start = 0
    for position in positions:
        parts.append(expression[start:position].strip())
        start = position + len(operator)
    parts.append(expression[start:].strip())
    return parts


def dataflow_filter_configuration(expression: Any) -> dict[str, Any] | None:
    """Descompone comparaciones simples unidas solo por AND u OR para un filtro DataFlow."""
    if not isinstance(expression, str) or not expression.strip():
        return None
    value = _strip_outer_parentheses(expression)
    arithmetic = re.fullmatch(
        r"([A-Za-z_]\w*\s*(?:<=|>=|<>|=|<|>)\s*)([+-]?\d+(?:\.\d+)?)"
        r"\s*([*+-])\s*([+-]?\d+(?:\.\d+)?)", value
    )
    if arithmetic:
        prefix, left, operator, right = arithmetic.groups()
        a, b = Decimal(left), Decimal(right)
        result = a * b if operator == "*" else a + b if operator == "+" else a - b
        value = prefix + format(result, "f")
    conjunction = _split_boolean(value, "and")
    disjunction = _split_boolean(value, "or")
    if len(conjunction) > 1 and len(disjunction) > 1:
        return None
    if len(conjunction) > 1:
        parts, logical = conjunction, "ALL"
    elif len(disjunction) > 1:
        parts, logical = disjunction, "ANY"
    else:
        parts, logical = [value], "ALL"

    filters = []
    for part in parts:
        part = _strip_outer_parentheses(part)
        negated = re.fullmatch(r"(?is)not\s*\((.*)\)", part)
        if negated is not None:
            part = _strip_outer_parentheses(negated.group(1))
        match = _DATAFLOW_FILTER.fullmatch(part)
        if match is None:
            return None
        field, operator, literal = match.groups()
        if negated is not None:
            operator = _NEGATED_FILTER_OPERATORS[operator]
        if literal in {"''", '""'}:
            return None
        if literal[0] in "'\"":
            quote = literal[0]
            literal = literal[1:-1].replace(quote * 2, quote)
        filters.append(
            {
                "columnName": field,
                "function": "EMPTY",
                "operator": _DATAFLOW_FILTER_OPERATORS[operator],
                "compareWith": "VALUE",
                "value": literal,
                "columnToCompareWith": "",
            }
        )
    return {"logicalOpType": logical, "filters": filters}


def _condition(value: Any) -> tuple[str, set[str]] | None:
    if not isinstance(value, str):
        return None
    expression = value.strip()
    membership = _CHARACTER_IN.fullmatch(expression)
    if membership is not None:
        field, negated, values = membership.groups()
        literals = [_qlik_text_literal(item.strip()) for item in values.split(",")]
        if any(item is None for item in literals):
            return None
        match = f"Match(RTrim([{field}]), {', '.join(literals)})"
        if negated:
            rendered = f"If(IsNull([{field}]), 1, {match} = 0)"
        else:
            rendered = f"If(IsNull([{field}]), 0, {match} > 0)"
        return rendered, {field.casefold()}

    parts = re.split(r"(?i)\s+or\s+", expression)
    comparisons = []
    field_name = None
    for part in parts:
        part = part.strip()
        if part.startswith("(") and part.endswith(")"):
            part = part[1:-1].strip()
        match = _COMPARISON.fullmatch(part)
        if match is None:
            return None
        field, operator, literal = match.groups()
        if len(parts) > 1 and operator != "=":
            return None
        if field_name is not None and field.casefold() != field_name.casefold():
            return None
        field_name = field
        comparisons.append(f"[{field}] {operator} {literal}")
    if len(comparisons) > 2:
        return None
    rendered = " or ".join(f"({comparison})" for comparison in comparisons)
    if len(comparisons) == 1:
        rendered = comparisons[0]
    return rendered, {field_name.casefold()}


def _literal(value: Any) -> tuple[str, str] | None:
    if not isinstance(value, str):
        return None
    if value.strip() in {"''", '\"\"'}:
        return "''", "text"
    translated = _qlik_expression(value)
    if translated is None or translated[1]:
        return None
    expression = translated[0]
    kind = "text" if expression.startswith("'") else "number"
    if kind == "number" and _SIGNED_INTEGER.fullmatch(expression) is None:
        return None
    return expression, kind


def conditional_qlik_expression(
    expression: str, conditional: Any, *, text_fallback: bool = False
) -> tuple[str, set[str]] | None:
    if not isinstance(conditional, dict):
        return None
    if set(conditional) == {"condition", "otherwise"}:
        branches = [{"condition": conditional["condition"], "expression": expression}]
    elif set(conditional) == {"branches", "otherwise"}:
        branches = conditional["branches"]
        if not isinstance(branches, list) or not 1 <= len(branches) <= 2:
            return None
    else:
        return None

    fallback = conditional["otherwise"]
    otherwise = _literal(fallback)
    if otherwise is None and isinstance(fallback, str) and re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*", fallback
    ):
        otherwise = (f"[{fallback}]", "field")
    if otherwise is None:
        return None
    results = []
    conditions = []
    for branch in branches:
        if not isinstance(branch, dict) or set(branch) != {"condition", "expression"}:
            return None
        condition = _condition(branch["condition"])
        result = _literal(branch["expression"])
        if condition is None or result is None:
            return None
        expected = otherwise[1]
        if expected == "field":
            expected = "text" if text_fallback else "number"
        if result[1] != expected:
            return None
        conditions.append(condition)
        results.append(result[0])

    rendered = otherwise[0]
    for (condition, _fields), result in reversed(list(zip(conditions, results, strict=True))):
        rendered = f"If({condition}, {result}, {rendered})"
    fields = set().union(*(fields for _, fields in conditions))
    if otherwise[1] == "field":
        fields.add(fallback.casefold())
    return rendered, fields


def text_assignment_fits(
    declared: Any, target: Any, expression: Any, conditional: Any
) -> bool | None:
    if not isinstance(expression, str):
        return None
    if conditional is None:
        values = [expression]
    elif isinstance(conditional, dict) and set(conditional) == {"condition", "otherwise"}:
        values = [expression, conditional["otherwise"]]
    elif isinstance(conditional, dict) and set(conditional) == {"branches", "otherwise"}:
        branches = conditional["branches"]
        if not isinstance(branches, list) or any(not isinstance(item, dict) for item in branches):
            return None
        values = [expression, conditional["otherwise"]]
        values.extend(item.get("expression") for item in branches)
    else:
        return None

    rendered = [
        _qlik_text_literal(value) if isinstance(value, str) else None for value in values
    ]
    if any(value is None for value in rendered):
        return None
    lengths = [len(value[1:-1]) for value in rendered if value is not None]
    if not declared:
        return all(length <= lengths[0] for length in lengths)
    if not isinstance(target, str) or not isinstance(declared, dict):
        return False
    if set(declared) != {target.casefold()}:
        return False
    specification = declared[target.casefold()]
    if (
        not isinstance(specification, list)
        or specification[0] != "String"
        or not isinstance(specification[1], int)
    ):
        return False
    return all(length <= specification[1] for length in lengths)
