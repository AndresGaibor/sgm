"""Lectura conservadora de proyectos SAS Studio en formato CPF v2."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CpfPort:
    id: str
    parent: str
    kind: str


@dataclass(frozen=True)
class CpfConnector:
    id: str
    sources: tuple[str, ...]
    targets: tuple[str, ...]


@dataclass(frozen=True)
class CpfNode:
    id: str
    kind: str
    parameter_keys: tuple[str, ...] = ()
    code: str | None = None
    subflow: CpfFlow | None = None
    label: str = ""
    dependencies: tuple[str, ...] = ()  # pasos del mismo flujo que deben ejecutarse antes


@dataclass(frozen=True)
class CpfFlow:
    id: str
    kind: str
    steps: tuple[CpfNode, ...]
    ports: tuple[CpfPort, ...]
    connectors: tuple[CpfConnector, ...]
    data_ids: tuple[str, ...] = ()

    def execution_order(self) -> tuple[CpfNode, ...]:
        """Pasos en orden de dependencia (conectores); empata por la posición original.

        Los conectores y `parameters.dependencies` definen las aristas. Los nodos `data` del flujo
        participan como vértices intermedios, pero no se devuelven.
        Si hay un ciclo, los pasos restantes siguen en su orden original.
        """
        owner = {port.id: port.parent for port in self.ports}
        position = {node.id: index for index, node in enumerate(self.steps)}
        vertices = [*position, *self.data_ids]
        successors: dict[str, set[str]] = {vertex: set() for vertex in vertices}
        for connector in self.connectors:
            for source in connector.sources:
                for target in connector.targets:
                    left, right = owner.get(source), owner.get(target)
                    if left in successors and right in successors and left != right:
                        successors[left].add(right)
        for node in self.steps:
            for dependency in node.dependencies:
                if dependency in position and dependency != node.id:
                    successors[dependency].add(node.id)
        indegree = dict.fromkeys(vertices, 0)
        for targets in successors.values():
            for target in targets:
                indegree[target] += 1
        by_id = {node.id: node for node in self.steps}
        ready = [vertex for vertex in vertices if indegree[vertex] == 0]
        ordered: list[CpfNode] = []
        done: set[str] = set()
        while ready:
            ready.sort(key=lambda vertex: position.get(vertex, len(position)))
            vertex = ready.pop(0)
            done.add(vertex)
            if vertex in by_id:
                ordered.append(by_id[vertex])
            for target in sorted(successors[vertex]):
                indegree[target] -= 1
                if indegree[target] == 0:
                    ready.append(target)
        ordered.extend(node for node in self.steps if node.id not in done)
        return tuple(ordered)


@dataclass(frozen=True)
class CpfCodeBlock:
    path: tuple[str, ...]
    source: str
    labels: tuple[str, ...] = ()  # etiqueta de cada subflujo `job` que contiene al bloque
    etiqueta: str = ""  # etiqueta del propio nodo de código


@dataclass(frozen=True)
class CpfNodeTypeSummary:
    kind: str
    count: int
    parameter_keys: tuple[str, ...]


@dataclass(frozen=True)
class CpfProject:
    root: CpfFlow

    def code_blocks(self) -> tuple[CpfCodeBlock, ...]:
        """Devuelve bloques SAS como texto y su ruta; no los interpreta ni ejecuta."""
        blocks: list[CpfCodeBlock] = []

        def visit(flow: CpfFlow, path: tuple[str, ...], labels: tuple[str, ...]) -> None:
            flow_path = (*path, flow.id)
            for node in flow.execution_order():
                if node.code is not None:
                    blocks.append(
                        CpfCodeBlock((*flow_path, node.id), node.code, labels, node.label)
                    )
                if node.subflow is not None:
                    visit(node.subflow, flow_path, (*labels, node.label or node.id))

        visit(self.root, (), ())
        return tuple(blocks)

    def node_inventory(self) -> tuple[CpfNodeTypeSummary, ...]:
        """Resume tipos y claves de parámetros sin conservar sus valores."""
        counts: Counter[str] = Counter()
        keys_by_kind: dict[str, set[str]] = {}

        def visit(flow: CpfFlow) -> None:
            for node in flow.steps:
                counts[node.kind] += 1
                keys_by_kind.setdefault(node.kind, set()).update(node.parameter_keys)
                if node.subflow is not None:
                    visit(node.subflow)

        visit(self.root)
        return tuple(
            CpfNodeTypeSummary(kind, counts[kind], tuple(sorted(keys_by_kind[kind])))
            for kind in sorted(counts)
        )


def parse_cpf_json(source: str) -> CpfProject:
    """Valida y lee un documento CPF v2, conservando orden, puertos y conectores."""
    try:
        document = json.loads(source)
    except (json.JSONDecodeError, TypeError) as error:
        raise ValueError("El documento CPF no contiene JSON válido") from error
    if not isinstance(document, dict):
        raise ValueError("La raíz del documento CPF debe ser un objeto")
    if document.get("version") != 2:
        raise ValueError("Solo se admite CPF versión 2")
    if document.get("type") != "job":
        raise ValueError("La raíz CPF debe ser un job")
    return CpfProject(_parse_flow(document, "raíz"))


def _parse_flow(value: dict[str, Any], location: str) -> CpfFlow:
    flow_id = _required_id(value, location)
    kind = value.get("type")
    if not isinstance(kind, str) or not kind:
        raise ValueError(f"El tipo del flujo {location} no es válido")

    raw_steps = value.get("steps", [])
    raw_ports = value.get("ports", [])
    raw_connectors = value.get("connectors", [])
    if not isinstance(raw_steps, list) or not isinstance(raw_ports, list):
        raise ValueError(f"Los pasos y puertos de {location} deben ser listas")
    if not isinstance(raw_connectors, list):
        raise ValueError(f"Los conectores de {location} deben ser una lista")

    step_ids: set[str] = set()
    nodes: list[CpfNode] = []
    for index, raw_node in enumerate(raw_steps):
        node_location = f"{location}.steps[{index}]"
        if not isinstance(raw_node, dict):
            raise ValueError(f"El paso {node_location} debe ser un objeto")
        node_id = _required_id(raw_node, node_location)
        if node_id in step_ids:
            raise ValueError(f"Identificador de paso duplicado en {location}: {node_id}")
        step_ids.add(node_id)
        node_kind = raw_node.get("type")
        if not isinstance(node_kind, str) or not node_kind:
            raise ValueError(f"El tipo del paso {node_location} no es válido")
        parameters = raw_node.get("parameters", {})
        if not isinstance(parameters, dict):
            raise ValueError(f"Los parámetros del paso {node_location} deben ser un objeto")
        parameter_keys = tuple(sorted(str(key) for key in parameters))
        code = None
        subflow = None
        if node_kind != "job":
            code_value = parameters.get("code")
            if code_value is not None and not isinstance(code_value, str):
                raise ValueError(f"El código del paso {node_location} debe ser texto")
            code = code_value
        if node_kind == "job":
            subflow = _parse_flow(raw_node, node_location)
        label = raw_node.get("label")
        raw_dependencies = parameters.get("dependencies", [])
        dependencies = (
            tuple(d for d in raw_dependencies if isinstance(d, str))
            if isinstance(raw_dependencies, list)
            else ()
        )
        nodes.append(
            CpfNode(
                node_id,
                node_kind,
                parameter_keys,
                code,
                subflow,
                label if isinstance(label, str) else "",
                dependencies,
            )
        )

    raw_data = value.get("nodes", [])
    if not isinstance(raw_data, list):
        raise ValueError(f"Los nodos de datos de {location} deben ser una lista")
    data_ids: list[str] = []
    for index, raw_node in enumerate(raw_data):
        data_id = _required_id(
            raw_node if isinstance(raw_node, dict) else {}, f"{location}.nodes[{index}]"
        )
        if data_id in step_ids or data_id in data_ids:
            raise ValueError(f"Identificador de paso duplicado en {location}: {data_id}")
        data_ids.append(data_id)

    ports: list[CpfPort] = []
    port_ids: set[str] = set()
    for index, raw_port in enumerate(raw_ports):
        port_location = f"{location}.ports[{index}]"
        if not isinstance(raw_port, dict):
            raise ValueError(f"El puerto {port_location} debe ser un objeto")
        port_id = _required_id(raw_port, port_location)
        properties = raw_port.get("properties", {})
        if not isinstance(properties, dict):
            raise ValueError(f"Las propiedades del puerto {port_id} deben ser un objeto")
        parent = properties.get("parent")
        port_kind = raw_port.get("type")
        if not isinstance(parent, str) or (parent not in step_ids and parent not in data_ids):
            raise ValueError(f"El puerto {port_id} referencia un paso padre inexistente")
        if not isinstance(port_kind, str) or not port_kind:
            raise ValueError(f"El tipo del puerto {port_id} no es válido")
        if port_id in port_ids:
            raise ValueError(f"Identificador de puerto duplicado en {location}: {port_id}")
        port_ids.add(port_id)
        ports.append(CpfPort(port_id, parent, port_kind))

    connectors: list[CpfConnector] = []
    connector_ids: set[str] = set()
    for index, raw_connector in enumerate(raw_connectors):
        connector_location = f"{location}.connectors[{index}]"
        if not isinstance(raw_connector, dict):
            raise ValueError(f"El conector {connector_location} debe ser un objeto")
        connector_id = _required_id(raw_connector, connector_location)
        if connector_id in connector_ids:
            raise ValueError(f"Identificador de conector duplicado en {location}: {connector_id}")
        connector_ids.add(connector_id)
        sources = _connector_ports(raw_connector, "sources", connector_id, port_ids)
        targets = _connector_ports(raw_connector, "targets", connector_id, port_ids)
        connectors.append(CpfConnector(connector_id, sources, targets))

    return CpfFlow(flow_id, kind, tuple(nodes), tuple(ports), tuple(connectors), tuple(data_ids))


def _required_id(value: dict[str, Any], location: str) -> str:
    identifier = value.get("id")
    if not isinstance(identifier, str) or not identifier:
        raise ValueError(f"Falta un identificador válido en {location}")
    return identifier


def _connector_ports(
    connector: dict[str, Any], side: str, connector_id: str, port_ids: set[str]
) -> tuple[str, ...]:
    values = connector.get(side, [])
    if not isinstance(values, list):
        raise ValueError(f"Los puertos {side} del conector {connector_id} deben ser una lista")
    result: list[str] = []
    for item in values:
        if not isinstance(item, dict):
            raise ValueError(
                f"El conector {connector_id} contiene una referencia de puerto inválida"
            )
        port_id = item.get("value")
        if not isinstance(port_id, str) or port_id not in port_ids:
            raise ValueError(f"El conector {connector_id} referencia un puerto inexistente")
        result.append(port_id)
    return tuple(result)
