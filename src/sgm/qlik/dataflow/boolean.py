"""Simplificación conservadora de condiciones mixtas para filtros DataFlow."""

from __future__ import annotations

import itertools
import re

from sgm.qlik.dataflow.conditionals import _split_boolean, _strip_outer_parentheses

_COMPARISON = re.compile(
    r'''(?i)^([A-Za-z_][A-Za-z0-9_]*)\s*(<>|<=|>=|=|<|>)\s*'''
    r'''("(?:[^"]|"")*"|'(?:[^']|'')*'|-?\d+(?:\.\d+)?)$'''
)
_NEGATED = re.compile(r"(?is)^not\s*\((.*)\)$")


def simplify_to_flat_filter(expression: str) -> str | None:
    """Reduce solo fórmulas equivalentes a una lista plana de AND/OR.

    El límite evita expansión exponencial y cualquier fórmula no reducible conserva
    el comportamiento pendiente del traductor.
    """
    display: dict[str, str] = {}
    tree = _parse(expression, display)
    if tree is None:
        return None

    atoms = sorted(_atoms(tree))
    if not atoms or len(atoms) > 5:
        return None
    assignments = [
        dict(zip(atoms, values, strict=True))
        for values in itertools.product((False, True), repeat=len(atoms))
    ]
    expected = tuple(_evaluate(tree, assignment) for assignment in assignments)

    for operator in ("and", "or"):
        for size in range(1, len(atoms) + 1):
            for indexes in itertools.combinations(range(len(atoms)), size):
                selected = [atoms[index] for index in indexes]
                for signs in itertools.product((False, True), repeat=size):
                    outputs = tuple(
                        _combine(
                            operator,
                            tuple(
                                assignment[atom] if positive else not assignment[atom]
                                for atom, positive in zip(selected, signs, strict=True)
                            ),
                        )
                        for assignment in assignments
                    )
                    if outputs == expected:
                        parts = [
                            display[atom] if positive else f"not ({display[atom]})"
                            for atom, positive in zip(selected, signs, strict=True)
                        ]
                        return f" {operator} ".join(f"({part})" for part in parts)
    return None


def _parse(expression: str, display: dict[str, str]) -> tuple | None:
    value = _strip_outer_parentheses(expression)
    disjunction = _split_boolean(value, "or")
    if len(disjunction) > 1:
        children = [_parse(part, display) for part in disjunction]
        return ("or", *children) if all(children) else None
    conjunction = _split_boolean(value, "and")
    if len(conjunction) > 1:
        children = [_parse(part, display) for part in conjunction]
        return ("and", *children) if all(children) else None
    negated = _NEGATED.fullmatch(value)
    if negated is not None:
        child = _parse(negated.group(1), display)
        return ("not", child) if child is not None else None
    match = _COMPARISON.fullmatch(value)
    if match is None:
        return None
    field, operator, literal = match.groups()
    key = f"{field.casefold()} {operator} {literal}"
    display.setdefault(key, value)
    return ("atom", key)


def _atoms(tree: tuple) -> set[str]:
    if tree[0] == "atom":
        return {tree[1]}
    return set().union(*(_atoms(child) for child in tree[1:]))


def _evaluate(tree: tuple, assignment: dict[str, bool]) -> bool:
    kind = tree[0]
    if kind == "atom":
        return assignment[tree[1]]
    if kind == "not":
        return not _evaluate(tree[1], assignment)
    values = (_evaluate(child, assignment) for child in tree[1:])
    return all(values) if kind == "and" else any(values)


def _combine(operator: str, values: tuple[bool, ...]) -> bool:
    return all(values) if operator == "and" else any(values)
