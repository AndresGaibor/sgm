"""Serialización versionada del resultado lógico para la herramienta validadora."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import asdict
from typing import Any

from sgm.qlik.dataflow.models import DataFlowGraph, DataFlowNode

CONTRACT = "sgm.qlik-dataflow.translation"
CONTRACT_VERSION = "1.0.0"
_STATUSES = {"soportado": "supported", "parcial": "partial", "pendiente": "pending"}


def serialize_translation(graph: DataFlowGraph) -> dict[str, Any]:
    """Serializa el grafo local, sus conexiones y los pendientes para revisión externa."""
    if any(edge.src_port != "DEFAULT" for edge in graph.edges):
        raise ValueError(
            f"El contrato {CONTRACT_VERSION} no representa puertos de salida; "
            "el grafo requiere una versión de contrato que los soporte."
        )
    nodes = [_serialize_node(node) for node in graph.nodes]
    statuses = {node["status"] for node in nodes}
    if "pending" in statuses:
        status = "pending"
    elif "partial" in statuses:
        status = "partial"
    else:
        status = "supported"
    return {
        "contract": CONTRACT,
        "contract_version": CONTRACT_VERSION,
        "status": status,
        "nodes": nodes,
        "connections": [
            {"source": edge.src, "target": edge.dst, "dataset": edge.dataset}
            for edge in graph.edges
        ],
        "issues": [issue for node in graph.nodes for issue in _issues(node)],
    }


def _serialize_node(node: DataFlowNode) -> dict[str, Any]:
    try:
        status = _STATUSES[node.status]
    except KeyError as error:
        raise ValueError(f"Estado DataFlow no incluido en el contrato: {node.status}") from error
    return {
        "id": node.id,
        "kind": node.kind,
        "status": status,
        "params": deepcopy(node.params),
        "notes": list(node.notes),
        "evidence": [asdict(item) for item in node.evidence],
    }


def _issues(node: DataFlowNode) -> list[dict[str, Any]]:
    status = _STATUSES.get(node.status)
    if status not in {"pending", "partial"}:
        return []
    code_status = status.upper()
    kind = node.kind.removeprefix("Pending:").strip()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", kind).strip("_").upper() or "NODE"
    missing_reason = not node.notes
    messages = node.notes or [f"El nodo {node.id} no incluye motivo para su estado {status}."]
    issues = []
    for message in messages:
        issues.append(
            {
                "code": (
                    f"QDF_{code_status}_REASON_MISSING"
                    if missing_reason
                    else f"QDF_{code_status}_{slug}"
                ),
                "severity": "error" if status == "pending" else "warning",
                "node_id": node.id,
                "message": message,
                "evidence": [asdict(item) for item in node.evidence],
            }
        )
    return issues
