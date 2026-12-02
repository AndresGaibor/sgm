"""Expresiones condicionales acotadas para Qlik DataFlow."""

from __future__ import annotations

import re
from typing import Any

from sgm.qlik_dataflow_expressions import (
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
    translated = _qlik_expression(value)
    if translated is None or translated[1]:
        return None
    expression = translated[0]
    kind = "text" if expression.startswith("'") else "number"
    if kind == "number" and _SIGNED_INTEGER.fullmatch(expression) is None:
        return None
    return expression, kind


def conditional_qlik_expression(
    expression: str, conditional: Any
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

    otherwise = _literal(conditional["otherwise"])
    if otherwise is None:
        return None
    results = []
    conditions = []
    for branch in branches:
        if not isinstance(branch, dict) or set(branch) != {"condition", "expression"}:
            return None
        condition = _condition(branch["condition"])
        result = _literal(branch["expression"])
        if condition is None or result is None or result[1] != otherwise[1]:
            return None
        conditions.append(condition)
        results.append(result[0])

    rendered = otherwise[0]
    for (condition, _fields), result in reversed(list(zip(conditions, results, strict=True))):
        rendered = f"If({condition}, {result}, {rendered})"
    return rendered, set().union(*(fields for _, fields in conditions))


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
