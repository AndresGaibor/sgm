"""Mapeos DataFlow básicos de nodos SAS y expresiones sencillas."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik_dataflow_models import DataFlowNode

_MAPPED_KINDS = {
    "read": "Source",
    "read_file": "Source",
    "filter": "Filter",
    "select": "Select fields",
    "rename": "Select fields",
    "aggregate": "Aggregate",
    "write": "Target",
    "write_file": "Target",
}

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INTEGER = re.compile(r"^\d+$")
_TEXT_FUNCTIONS = {"UPCASE": "Upper", "LOWCASE": "Lower", "STRIP": "Trim"}


def _qlik_expression(expression: str) -> tuple[str, set[str]] | None:
    expression = expression.strip()
    if _SIMPLE_FIELD.fullmatch(expression):
        return f"[{expression}]", {expression.casefold()}

    numeric_input = re.fullmatch(
        r"(?i)INPUT\s*\(\s*(?:LEFT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)"
        r"|([A-Za-z_][A-Za-z0-9_]*))\s*,\s*(\d{1,2})\.0*\s*\)",
        expression,
    )
    if numeric_input is not None:
        left_field, plain_field, width_text = numeric_input.groups()
        field = left_field or plain_field
        width = int(width_text)
        if 1 <= width <= 32:
            value = f"LTrim([{field}])" if left_field else f"[{field}]"
            return (
                f"Num#(Trim(Left({value}, {width})), '#', '.', '')",
                {field.casefold()},
            )

    compress = re.fullmatch(
        r"(?i)COMPRESS\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*'([^']+)'"
        r"\s*(?:,\s*(['\"])(K)\3\s*)?\)",
        expression,
    )
    if compress is not None:
        field, characters, modifier = compress.group(1, 2, 4)
        if characters.isascii() and characters.isprintable():
            function = "KeepChar" if modifier else "PurgeChar"
            return f"{function}([{field}], '{characters}')", {field.casefold()}

    function = re.fullmatch(
        r"(?i)(UPCASE|LOWCASE|STRIP|COMPRESS)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        expression,
    )
    if function is not None:
        field = function.group(2)
        name = function.group(1).upper()
        rendered = (
            f"PurgeChar([{field}], ' ')"
            if name == "COMPRESS"
            else f"{_TEXT_FUNCTIONS[name]}([{field}])"
        )
        return rendered, {field.casefold()}

    operand = r"[A-Za-z_][A-Za-z0-9_]*|\d+"
    match = re.fullmatch(
        rf"(?P<left>{operand})\s*(?P<operator>[+*\-])\s*(?P<right>{operand})",
        expression,
    )
    if match is None:
        return None

    rendered = []
    fields = set()
    for value in (match["left"], match["right"]):
        if _SIMPLE_FIELD.fullmatch(value):
            rendered.append(f"[{value}]")
            fields.add(value.casefold())
        elif _INTEGER.fullmatch(value):
            rendered.append(value)
        else:
            return None
    return f"{rendered[0]} {match['operator']} {rendered[1]}", fields


def _node(node_id: str, kind: str, params: dict, evidence: list[Evidence]) -> DataFlowNode:
    component = _MAPPED_KINDS.get(kind)
    if kind == "filter":
        status = "parcial"
        notes = ["La equivalencia de la expresión SAS no está validada para Qlik DataFlow."]
    elif kind in {"read", "read_file"}:
        status = "pendiente"
        notes = ["Falta configurar el recurso de origen en Qlik DataFlow."]
    elif kind in {"write", "write_file"}:
        status = "pendiente"
        notes = ["Falta configurar el recurso de destino en Qlik DataFlow."]
    elif kind == "aggregate":
        status = "pendiente"
        notes = ["El tipo de entrada requerido por el agregado no está demostrado."]
    elif kind == "select" and params.get("mode") == "drop":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para enumerar los campos que deben conservarse."]
    elif kind == "rename":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para preservar las columnas no renombradas."]
    elif kind == "select":
        status = "parcial"
        notes = ["La configuración de campos debe validarse en un DataFlow real."]
    else:
        status = "pendiente"
        component = f"Pending:{kind}"
        notes = [f"No hay un mapeo Qlik DataFlow confirmado para {kind}."]

    return DataFlowNode(
        id=node_id,
        kind=component or f"Pending:{kind}",
        params=deepcopy(params),
        status=status,
        notes=notes,
        evidence=list(evidence),
    )


def _derive_nodes(
    node_id: str, params: dict[str, Any], evidence: list[Evidence]
) -> list[DataFlowNode]:
    assignments = params.get("assignments")
    if not isinstance(assignments, list) or not assignments:
        return [_node(node_id, "derive", params, evidence)]

    nodes = []
    for index, assignment in enumerate(assignments, 1):
        assignment_id = f"{node_id}:field:{index}" if len(assignments) > 1 else node_id
        if not isinstance(assignment, dict):
            nodes.append(_pending_derive(assignment_id, {"value": assignment}, evidence))
            continue

        target = assignment.get("target")
        expression = assignment.get("expression")
        translated = _qlik_expression(expression) if isinstance(expression, str) else None
        extra_assignment_params = set(assignment) - {"target", "expression", "origin"}
        supported = (
            isinstance(target, str)
            and _SIMPLE_FIELD.fullmatch(target) is not None
            and translated is not None
            and target.casefold() not in translated[1]
            and not extra_assignment_params
            and not params.get("declared")
            and not params.get("estado")
            and params.get("modo") in {None, "agrega"}
        )
        if not supported:
            nodes.append(_pending_derive(assignment_id, {"assignments": [assignment]}, evidence))
            continue

        notes = [
            "Falta el esquema de entrada para confirmar que el campo destino no existe ya.",
            "La equivalencia de tipos y valores faltantes debe validarse en DataFlow.",
            "Funciones de texto limitadas a un campo y sin opciones; charset, colación "
            "y missing deben validarse.",
        ]
        if isinstance(expression, str) and re.match(r"(?i)INPUT\s*\(", expression.strip()):
            notes[2] = (
                "La conversión INPUT se limita a informat numérico w. con d=0; la notación "
                "científica y los valores missing/invalidos deben validarse en Qlik."
            )

        nodes.append(
            DataFlowNode(
                id=assignment_id,
                kind="Calculate fields",
                params={
                    "fields": [{"name": target, "expression": translated[0]}],
                    "source_assignment": deepcopy(assignment),
                },
                status="parcial",
                notes=notes,
                evidence=list(evidence),
            )
        )
    return nodes


def _pending_derive(node_id: str, params: dict[str, Any], evidence: list[Evidence]) -> DataFlowNode:
    node = _node(node_id, "derive", params, evidence)
    node.notes = ["No hay un conversor SAS a expresiones Qlik para esta asignación."]
    return node
