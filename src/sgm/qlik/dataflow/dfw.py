"""Emisión de un `.dfw` sintético para validación estructural local."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from sgm.qlik.dataflow.dfw_processors import _require, component_for_node
from sgm.qlik.dataflow.models import DataFlowGraph

_NAMESPACE = "sgm.qlik-dataflow.local-dfw.v1"


def _id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"{_NAMESPACE}:{value}"))


def _handle(node_id: str, direction: str, name: str = "DEFAULT") -> dict[str, str]:
    return {"id": _id(f"handle:{node_id}:{direction}:{name}"), "type": name}


def serialize_local_dfw(graph: DataFlowGraph) -> dict[str, Any]:
    """Serializa candidatos conocidos; placeholders producidos aquí no son importables."""
    node_ids = [node.id for node in graph.nodes]
    if len(node_ids) != len(set(node_ids)):
        raise ValueError("DataFlowGraph contiene ids de nodo duplicados.")
    if any(
        node.kind.startswith("Pending:")
        or node.status == "pendiente"
        and node.kind not in {"Source", "Target"}
        for node in graph.nodes
    ):
        node = next(
            node
            for node in graph.nodes
            if node.kind.startswith("Pending:")
            or node.status == "pendiente"
            and node.kind not in {"Source", "Target"}
        )
        raise ValueError(f"Nodo {node.id} ({node.kind}): no se emite un nodo pendiente.")
    if not any(node.kind == "Source" for node in graph.nodes):
        raise ValueError("DataFlowGraph requiere al menos un Source para producir un `.dfw` local.")
    if not any(node.kind == "Target" for node in graph.nodes):
        raise ValueError("DataFlowGraph requiere al menos un Target para producir un `.dfw` local.")
    node_map = {node.id: node for node in graph.nodes}
    if sum(node.kind == "Script" for node in graph.nodes) > 50:
        raise ValueError("DataFlow admite como máximo 50 procesadores Script por flujo.")
    for edge in graph.edges:
        if edge.src not in node_map or edge.dst not in node_map:
            raise ValueError(f"Arista {edge.src} → {edge.dst} refiere nodos inexistentes.")

    nodes, sources, handle_maps = [], [], {}
    for position, node in enumerate(graph.nodes):
        qlik_id = _id(f"node:{node.id}")
        incoming_edges = [edge for edge in graph.edges if edge.dst == node.id]
        outgoing_edges = [edge for edge in graph.edges if edge.src == node.id]
        if node.kind == "Source":
            _require(not incoming_edges, node, "Source no puede tener entradas.")
            source_id = _id(f"source:{node.id}")
            component_type = "analyticsSource"
            properties = {
                "dataEntity": {"entityId": source_id},
                "configuration": {},
                "type": "dataset",
            }
            sources.append({"sourceId": source_id})
            node_type = "source"
        elif node.kind == "Target":
            _require(not outgoing_edges, node, "Target no puede tener salidas.")
            component_type, config = (
                "analyticsTarget",
                {
                    "name": f"LOCAL_ONLY_{node.id}",
                    "settings": {
                        "spaceName": "LOCAL_ONLY",
                        "fileName": "LOCAL_ONLY/output",
                        "extension": "csv",
                        "format": "txt",
                        "connectionName": "LOCAL_ONLY",
                        "treatAsRelative": False,
                    },
                    "$datasourceId": "LOCAL_ONLY",
                    "$state": "CONFIGURED",
                },
            )
            properties, node_type = {"configuration": config}, "target"
        else:
            component_type, config = component_for_node(node)
            if node.kind == "Script":
                config["schemaEntityId"] = _id(f"script-schema:{node.id}")
            properties, node_type = {"configuration": config}, "processor"

        incoming = []
        if node_type != "source":
            if node.kind == "Join":
                _require(len(incoming_edges) == 2, node, "Join requiere exactamente dos entradas.")
                input_order = node.params.get("input_order", [])
                _require(
                    not input_order
                    or len(set(input_order)) == 2
                    and set(input_order) == {edge.src for edge in incoming_edges},
                    node,
                    "Join no conserva el orden de entrada declarado.",
                )
                names = ["DEFAULT", "LOOKUP"]
            elif node.kind == "Script" and len(incoming_edges) > 1:
                order = node.params.get("input_order", [])
                _require(
                    len(order) == len(incoming_edges)
                    and set(order) == {edge.src for edge in incoming_edges},
                    node,
                    "Script no conserva el orden de entrada declarado.",
                )
                names = ["DEFAULT", *[f"OPTIONAL_{i}" for i in range(1, len(order))]]
            elif node.kind == "Union":
                _require(len(incoming_edges) >= 2, node, "Union requiere al menos dos entradas.")
                input_order = node.params.get("input_order", [])
                _require(
                    not input_order
                    or len(set(input_order)) == len(incoming_edges)
                    and set(input_order) == {edge.src for edge in incoming_edges},
                    node,
                    "Union no conserva el orden de entrada declarado.",
                )
                names = [
                    "DEFAULT",
                    *[f"OPTIONAL_{index}" for index in range(1, len(incoming_edges))],
                ]
            else:
                _require(
                    len(incoming_edges) == 1,
                    node,
                    "el procesador requiere exactamente una entrada.",
                )
                names = ["DEFAULT"]
            incoming = [_handle(node.id, "incoming", name) for name in names]
        if node.kind == "Fork":
            outgoing_names = ["DEFAULT", *[f"OPTIONAL_{index}" for index in range(1, 10)]]
        else:
            outgoing_names = ["DEFAULT"]
        outgoing = (
            [_handle(node.id, "outgoing", name) for name in outgoing_names]
            if node_type != "target"
            else []
        )
        handle_maps[node.id] = {"incoming": incoming, "outgoing": outgoing}
        nodes.append(
            {
                "type": node_type,
                "id": qlik_id,
                "label": f"LOCAL_ONLY_{node.id}",
                "graphical": {"position": {"x": position * 280 + 60, "y": 120}},
                "handles": handle_maps[node.id],
                "component": {"type": component_type, "properties": properties},
            }
        )

    edges = []
    destination_counts: dict[str, int] = {}
    for edge in graph.edges:
        target_index = destination_counts.get(edge.dst, 0)
        target = node_map[edge.dst]
        order = target.params.get("input_order", [])
        if target.kind in {"Join", "Union", "Script"} and edge.src in order:
            target_index = order.index(edge.src)
        source_handles = handle_maps[edge.src]["outgoing"]
        target_handles = handle_maps[edge.dst]["incoming"]
        if not source_handles or target_index >= len(target_handles):
            raise ValueError(f"Arista {edge.src} → {edge.dst}: no se pudo asignar un handle.")
        source_handle = next(
            (handle for handle in source_handles if handle["type"] == edge.src_port), None
        )
        if source_handle is None:
            raise ValueError(
                f"Arista {edge.src} → {edge.dst}: puerto de salida {edge.src_port} inválido."
            )
        edges.append(
            {
                "id": _id(f"edge:{edge.src}:{edge.dst}:{edge.src_port}:{target_index}"),
                "sourceHandle": source_handle["id"],
                "targetHandle": target_handles[target_index]["id"],
            }
        )
        destination_counts[edge.dst] = destination_counts.get(edge.dst, 0) + 1

    dataflow_id = _id("dataflow")
    return {
        "dataflow": {
            "id": dataflow_id,
            "description": "SOLO VALIDACION ESTRUCTURAL LOCAL; NO IMPORTABLE",
            "name": "LOCAL_ONLY_SAS_TRANSLATION",
            "context": {
                "projectId": _id("project"),
                "dataAppId": _id("project"),
                "version": 1,
                "usage": "DATAFLOW_PREP",
            },
            "graph": {"nodes": nodes, "edges": edges},
        },
        "sources": sources,
        "subflows": [],
        "projections": [],
        "schemas": [],
        "collationLocale": "en-US",
        "modelVersion": "1.0.0",
    }


def write_local_dfw(graph: DataFlowGraph, path: str | Path) -> Path:
    """Escribe JSON UTF-8 .dfw para validación local, con formato determinista."""
    output = Path(path)
    output.write_text(
        json.dumps(serialize_local_dfw(graph), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output
