"""Mapeo local de la IR SAS a un grafo lógico Qlik DataFlow."""

from __future__ import annotations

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


def _nodes_for(operator: Operator) -> list[DataFlowNode]:
    steps = operator.params.get("steps")
    if operator.kind != "map" or not isinstance(steps, list) or not steps:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]
    if "branches" in operator.params:
        return [_node(operator.id, operator.kind, operator.params, operator.evidence)]

    return [
        _node(
            f"{operator.id}:step:{index}",
            str(step.get("kind", "unknown")),
            step.get("params") if isinstance(step.get("params"), dict) else {},
            operator.evidence,
        )
        for index, step in enumerate(steps, 1)
    ]


def map_graph(graph: Graph) -> DataFlowGraph:
    """Representa la IR sin certificar equivalencias ni crear recursos Qlik."""
    by_operator = {
        op_id: _nodes_for(graph.operator(op_id)) for op_id in graph.topological()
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
