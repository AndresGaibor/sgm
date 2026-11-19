"""Mapeo local de la IR SAS a un grafo lógico Qlik DataFlow."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from sgm.ir.models import Evidence, Graph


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
    "aggregate": "Aggregate",
    "write": "Target",
}


def map_graph(graph: Graph) -> DataFlowGraph:
    """Representa la IR sin certificar equivalencias ni crear recursos Qlik."""
    nodes = []
    for operator in graph.operators():
        kind = _MAPPED_KINDS.get(operator.kind)
        if operator.kind == "filter":
            status = "parcial"
            notes = ["La equivalencia de la expresión SAS no está validada para Qlik DataFlow."]
        elif operator.kind == "read":
            status = "pendiente"
            notes = ["Falta configurar la ubicación de origen en Qlik DataFlow."]
        elif operator.kind == "write":
            status = "pendiente"
            notes = ["Falta configurar la ubicación de destino en Qlik DataFlow."]
        elif operator.kind == "aggregate":
            status = "pendiente"
            notes = ["El tipo de entrada requerido por el agregado no está demostrado."]
        else:
            status = "pendiente"
            kind = f"Pending:{operator.kind}"
            notes = [f"No hay un mapeo Qlik DataFlow confirmado para {operator.kind}."]
        nodes.append(
            DataFlowNode(
                id=operator.id,
                kind=kind or f"Pending:{operator.kind}",
                params=deepcopy(operator.params),
                status=status,
                notes=notes,
                evidence=list(operator.evidence),
            )
        )

    edges = [DataFlowEdge(edge.src, edge.dst, edge.dataset) for edge in graph.edges()]
    return DataFlowGraph(nodes=nodes, edges=edges)
