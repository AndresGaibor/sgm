"""Tipos del grafo lógico Qlik DataFlow."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sgm.ir.models import Evidence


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
    src_port: str = "DEFAULT"


@dataclass
class DataFlowGraph:
    nodes: list[DataFlowNode]
    edges: list[DataFlowEdge]
