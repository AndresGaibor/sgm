"""Mapeo local de la IR SAS a un grafo lógico Qlik DataFlow."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from sgm.ir.models import Evidence, Graph, Operator


@dataclass
class DataFlowNode:
    id: str
    kind: str
    params: dict[str, Any]
    status: str
    notes: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)


@dataclass(frozen=True)
class DataFlowEdge:
    src: str
    dst: str
    dataset: str


@dataclass
class DataFlowGraph:
    nodes: list[DataFlowNode]
    edges: list[DataFlowEdge]


_MAPPED_KINDS = {
    "read": "Source",
    "filter": "Filter",
    "select": "Select fields",
    "rename": "Select fields",
    "aggregate": "Aggregate",
    "write": "Target",
}

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_INTEGER = re.compile(r"^\d+$")


def _qlik_expression(expression: str) -> tuple[str, set[str]] | None:
    expression = expression.strip()
    if _SIMPLE_FIELD.fullmatch(expression):
        return f"[{expression}]", {expression.casefold()}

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
    elif kind == "read":
        status = "pendiente"
        notes = ["Falta configurar la ubicación de origen en Qlik DataFlow."]
    elif kind == "write":
        status = "pendiente"
        notes = ["Falta configurar la ubicación de destino en Qlik DataFlow."]
    elif kind == "aggregate":
        status = "pendiente"
        notes = ["El tipo de entrada requerido por el agregado no está demostrado."]
    elif kind == "select" and params.get("mode") == "drop":
        status = "pendiente"
        notes = ["Falta el esquema de entrada para enumerar los campos que deben conservarse."]
    elif kind in {"select", "rename"}:
        status = "parcial"
        notes = ["La configuración de campos debe validarse en un DataFlow real."]
        if kind == "rename":
            notes.append("Falta confirmar el esquema completo que debe conservar el renombrado.")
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
        assignment_id = (
            f"{node_id}:field:{index}" if len(assignments) > 1 else node_id
        )
        if not isinstance(assignment, dict):
            nodes.append(_pending_derive(assignment_id, {"value": assignment}, evidence))
            continue

        target = assignment.get("target")
        expression = assignment.get("expression")
        translated = (
            _qlik_expression(expression) if isinstance(expression, str) else None
        )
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
            nodes.append(
                _pending_derive(assignment_id, {"assignments": [assignment]}, evidence)
            )
            continue

        nodes.append(
            DataFlowNode(
                id=assignment_id,
                kind="Calculate fields",
                params={
                    "fields": [
                        {"name": target, "expression": translated[0]}
                    ],
                    "source_assignment": deepcopy(assignment),
                },
                status="parcial",
                notes=[
                    "Falta el esquema de entrada para confirmar que el campo destino no existe ya.",
                    "La equivalencia de tipos y valores faltantes debe validarse en DataFlow.",
                ],
                evidence=list(evidence),
            )
        )
    return nodes


def _pending_derive(
    node_id: str, params: dict[str, Any], evidence: list[Evidence]
) -> DataFlowNode:
    node = _node(node_id, "derive", params, evidence)
    node.notes = [
        "No hay un conversor SAS a expresiones Qlik para esta asignación."
    ]
    return node


def _join_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
) -> DataFlowNode:
    join_type = params.get("join_type")
    keys = params.get("keys")
    supported = (
        len(input_order) == 2
        and isinstance(join_type, str)
        and join_type in {"inner", "left", "right", "full"}
        and isinstance(keys, list)
        and bool(keys)
        and params.get("condition") is None
        and params.get("modo") != "merge"
        and not params.get("in_flags")
    )
    conditions = []
    if supported:
        for pair in keys:
            if (
                not isinstance(pair, (list, tuple))
                or len(pair) != 2
                or not all(isinstance(key, str) for key in pair)
            ):
                supported = False
                break
            left = pair[0].rsplit(".", 1)[-1]
            right = pair[1].rsplit(".", 1)[-1]
            if not _SIMPLE_FIELD.fullmatch(left) or not _SIMPLE_FIELD.fullmatch(right):
                supported = False
                break
            conditions.append({"left_key": left, "right_key": right})

    if not supported:
        node = _node(node_id, "join", params, evidence)
        node.notes = [
            "El mapeo inicial exige dos entradas, llaves simples y un tipo soportado.",
            "MERGE, cross y condiciones arbitrarias quedan pendientes.",
        ]
        return node

    return DataFlowNode(
        id=node_id,
        kind="Join",
        params={
            "join_type": join_type,
            "conditions": conditions,
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar cómo se comparan llaves missing SAS y NULL Qlik.",
            "El esquema de salida debe revisarse por campos duplicados y renombrados.",
        ],
        evidence=list(evidence),
    )


def _union_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
) -> DataFlowNode:
    branches = params.get("columns_by_branch")
    supported = (
        len(input_order) >= 2
        and isinstance(params.get("all"), bool)
        and params.get("sources") == []
        and params.get("op") is None
        and not params.get("outer_union_corr")
        and isinstance(branches, list)
        and len(branches) == len(input_order)
    )
    columns = []
    if supported:
        for branch in branches:
            if (
                not isinstance(branch, list)
                or not branch
                or not all(
                    isinstance(column, str) and _SIMPLE_FIELD.fullmatch(column)
                    for column in branch
                )
                or len({column.casefold() for column in branch}) != len(branch)
            ):
                supported = False
                break
            normalized = [column.casefold() for column in branch]
            if columns and normalized != [column.casefold() for column in columns]:
                supported = False
                break
            columns = branch

    if not supported:
        return _node(node_id, "union", params, evidence)

    return DataFlowNode(
        id=node_id,
        kind="Union",
        params={
            "union_all": params["all"],
            "columns": list(columns),
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar tipos, NULL y eliminación de duplicados en Qlik DataFlow."
        ],
        evidence=list(evidence),
    )


def _nodes_for(operator: Operator, input_order: list[str]) -> list[DataFlowNode]:
    steps = operator.params.get("steps")
    if operator.kind != "map":
        if operator.kind == "derive":
            return _derive_nodes(operator.id, operator.params, operator.evidence)
        if operator.kind == "join":
            return [_join_node(operator.id, operator.params, operator.evidence, input_order)]
        if operator.kind == "union":
            return [_union_node(operator.id, operator.params, operator.evidence, input_order)]
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if not isinstance(steps, list) or not steps:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if "branches" in operator.params:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]

    nodes = []
    for index, step in enumerate(steps, 1):
        step_id = f"{operator.id}:step:{index}"
        kind = str(step.get("kind", "unknown"))
        step_params = step.get("params") if isinstance(step.get("params"), dict) else {}
        if kind == "derive":
            if (
                step_params.get("assignments") == []
                and set(step_params).issubset({"assignments", "outputs"})
            ):
                continue
            nodes.extend(_derive_nodes(step_id, step_params, operator.evidence))
        elif kind == "join":
            nodes.append(
                _join_node(
                    step_id,
                    step_params,
                    operator.evidence,
                    input_order if index == 1 else [],
                )
            )
        else:
            nodes.append(_node(step_id, kind, step_params, operator.evidence))
    return nodes or [_node(operator.id, operator.kind, operator.params, operator.evidence)]


def map_graph(graph: Graph) -> DataFlowGraph:
    """Representa la IR sin certificar equivalencias ni crear recursos Qlik."""
    by_operator = {
        op_id: _nodes_for(graph.operator(op_id), graph.predecessors(op_id))
        for op_id in graph.topological()
    }
    nodes = [node for group in by_operator.values() for node in group]
    edges = []
    for group in by_operator.values():
        edges.extend(
            DataFlowEdge(left.id, right.id, "(interno)")
            for left, right in zip(group, group[1:], strict=False)
        )
    for edge in graph.edges():
        edges.append(
            DataFlowEdge(by_operator[edge.src][-1].id, by_operator[edge.dst][0].id, edge.dataset)
        )
    node_order = {node.id: index for index, node in enumerate(nodes)}
    edges.sort(key=lambda edge: node_order[edge.src])
    return DataFlowGraph(nodes=nodes, edges=edges)
