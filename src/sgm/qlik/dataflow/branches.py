"""Bajada acotada de salidas condicionales SAS a rutas DataFlow."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.boolean import simplify_to_flat_filter
from sgm.qlik.dataflow.conditionals import dataflow_filter_configuration
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowNode


@dataclass
class BranchMap:
    nodes: list[DataFlowNode]
    entry: str | None
    outputs: dict[str, tuple[str, str]]
    edges: list[DataFlowEdge]
    continuation: tuple[str, str] | None = None
    consumers: dict[str, tuple[str, str]] = field(default_factory=dict)


def _port(index: int) -> str:
    return "DEFAULT" if index == 0 else f"OPTIONAL_{index}"


def _fork(node_id: str, ports: list[str], evidence: list[Evidence]) -> DataFlowNode:
    return DataFlowNode(
        node_id,
        "Fork",
        {"output_ports": ports},
        "parcial",
        notes=["Fork duplica filas por puertos observados en los `.dfw` de referencia."],
        evidence=list(evidence),
    )


def _merge_output_routes(
    node_id: str,
    outputs: list[str],
    routes: dict[str, list[tuple[str, str]]],
    nodes: list[DataFlowNode],
    edges: list[DataFlowEdge],
    evidence: list[Evidence],
) -> dict[str, tuple[str, str]] | None:
    merged = {}
    for index, dataset in enumerate(outputs, 1):
        endpoints = routes.get(dataset.casefold(), [])
        if not endpoints:
            return None
        if len(endpoints) == 1:
            merged[dataset.casefold()] = endpoints[0]
            continue
        union_id = f"{node_id}:union:{index}"
        nodes.append(
            DataFlowNode(
                union_id,
                "Union",
                {
                    "union_all": True,
                    "input_order": [source for source, _ in endpoints],
                },
                "parcial",
                notes=[
                    "Union ALL reúne las escrituras SAS al mismo dataset y conserva "
                    "filas repetidas; "
                    "tipos y NULL requieren validación en Qlik."
                ],
                evidence=list(evidence),
            )
        )
        edges.extend(
            DataFlowEdge(source, union_id, dataset, source_port)
            for source, source_port in endpoints
        )
        merged[dataset.casefold()] = (union_id, "DEFAULT")
    return merged


def lower_branched_map(
    node_id: str, params: dict[str, Any], evidence: list[Evidence], input_count: int
) -> BranchMap | None:
    """Mapea solo ramas sin efectos laterales, con salidas completas y condiciones acotadas."""
    outputs = params.get("outputs")
    branches = params.get("branches")
    if (
        input_count != 1
        or params.get("steps") != []
        or not isinstance(outputs, list)
        or not outputs
        or not all(isinstance(item, str) and item for item in outputs)
        or len({item.casefold() for item in outputs}) != len(outputs)
        or not isinstance(branches, list)
        or not branches
        or len(branches) > 10
    ):
        return None

    lowered = []
    continuation_count = 0
    for index, branch in enumerate(branches):
        if not isinstance(branch, dict):
            return None
        expression = branch.get("expression")
        branch_outputs = branch.get("outputs")
        if branch.get("continue"):
            if expression is not None or branch_outputs != [] or continuation_count:
                return None
            lowered.append((index, None, None, [], True))
            continuation_count += 1
            continue
        if (
            not isinstance(branch_outputs, list)
            or not branch_outputs
            or len(branch_outputs) > 10
            or not all(isinstance(item, str) and item for item in branch_outputs)
            or len({item.casefold() for item in branch_outputs}) != len(branch_outputs)
        ):
            return None
        config = None if expression is None else dataflow_filter_configuration(expression)
        if expression is not None and config is None:
            simplified = simplify_to_flat_filter(expression)
            if simplified is not None:
                config = dataflow_filter_configuration(simplified)
        if expression is not None and config is None:
            return None
        lowered.append((index, expression, config, branch_outputs, False))
    if {
        item.casefold()
        for _, _, _, destinations, is_continue in lowered
        if not is_continue
        for item in destinations
    } != {item.casefold() for item in outputs}:
        return None

    conditional = [
        expression is not None
        for _, expression, _, _, is_continue in lowered
        if not is_continue
    ]
    if not any(conditional) and len(lowered) == 1 and len(outputs) == 1:
        return BranchMap([], None, {}, [])

    nodes = []
    edges = []
    branch_fork = None
    if len(lowered) > 1:
        branch_fork = _fork(node_id, [_port(index) for index in range(len(lowered))], evidence)
        nodes.append(branch_fork)
        entry = branch_fork.id
    else:
        entry = None
    routes: dict[str, list[tuple[str, str]]] = {}
    continuation = None
    for route_index, (branch_index, expression, config, branch_outputs, is_continue) in enumerate(
        lowered
    ):
        if is_continue:
            if branch_fork is None:
                return None
            continuation = (branch_fork.id, _port(route_index))
            continue
        branch_source = None
        branch_port = "DEFAULT"
        if expression is not None:
            filter_id = f"{node_id}:branch:{branch_index + 1}"
            filter_node = DataFlowNode(
                filter_id,
                "Filter",
                {"filter_config": config, "source_expression": expression},
                "parcial",
                notes=[
                    "Las condiciones SAS se convierten a comparaciones DataFlow; el tratamiento "
                    "de missing/NULL requiere validación del motor."
                ],
                evidence=list(evidence),
            )
            nodes.append(filter_node)
            branch_source = filter_id
            if branch_fork is not None:
                edges.append(
                    DataFlowEdge(branch_fork.id, filter_id, "(rama)", _port(route_index))
                )
            elif entry is None:
                entry = filter_id
        elif branch_fork is not None:
            branch_source = branch_fork.id
            branch_port = _port(route_index)

        if len(branch_outputs) == 1:
            if branch_source is None:
                routes.setdefault(branch_outputs[0].casefold(), []).append((node_id, "DEFAULT"))
            else:
                routes.setdefault(branch_outputs[0].casefold(), []).append(
                    (branch_source, branch_port)
                )
            continue

        output_fork_id = f"{node_id}:branch:{branch_index + 1}:outputs"
        output_fork = _fork(
            output_fork_id, [_port(index) for index in range(len(branch_outputs))], evidence
        )
        nodes.append(output_fork)
        if branch_source is not None:
            edges.append(
                DataFlowEdge(branch_source, output_fork_id, "(salidas)", branch_port)
            )
        elif entry is None:
            entry = output_fork_id
        for output_index, dataset in enumerate(branch_outputs):
            routes.setdefault(dataset.casefold(), []).append(
                (output_fork_id, _port(output_index))
            )

    merged_routes = _merge_output_routes(node_id, outputs, routes, nodes, edges, evidence)
    if merged_routes is None:
        return None
    return BranchMap(nodes, entry, merged_routes, edges, continuation)


def lower_split(
    node_id: str, params: dict[str, Any], evidence: list[Evidence], input_count: int
) -> BranchMap | None:
    """Distribuye una misma fila a destinos OUTPUT explícitos."""
    targets = params.get("targets")
    if (
        input_count != 1
        or not isinstance(targets, list)
        or not 2 <= len(targets) <= 10
        or not all(isinstance(target, str) and target for target in targets)
        or len({target.casefold() for target in targets}) != len(targets)
        or params.get("branch") not in {None, "then"}
    ):
        return None
    condition = params.get("condition")
    config = dataflow_filter_configuration(condition) if condition else None
    if condition and config is None:
        return None
    fork = _fork(node_id + ":fork", [_port(i) for i in range(len(targets))], evidence)
    nodes, edges = [fork], []
    source = fork.id
    if config is not None:
        filter_node = DataFlowNode(
            node_id + ":filter", "Filter",
            {"filter_config": config, "source_expression": condition}, "parcial",
            ["Validar missing/NULL del filtro SAS en Qlik."], list(evidence),
        )
        nodes.insert(0, filter_node)
        edges.append(DataFlowEdge(filter_node.id, fork.id, "(salidas)"))
        source = filter_node.id
    outputs = {target.casefold(): (fork.id, _port(i)) for i, target in enumerate(targets)}
    return BranchMap(nodes, source, outputs, edges)


def lower_aggregate_consumer_map(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_count: int,
    consumers: dict[str, dict[str, Any]],
) -> BranchMap | None:
    """Baja filtros SQL fusionados solo si cada rama declara su agregado consumidor."""
    branches = params.get("branches")
    if (
        input_count != 1
        or params.get("steps") not in (None, [])
        or not isinstance(branches, list)
        or not 2 <= len(branches) <= 10
        or len(consumers) != len(branches)
    ):
        return None
    endpoints = {}
    for branch in branches:
        if (
            not isinstance(branch, dict)
            or branch.get("outputs") != []
            or branch.get("continue")
            or not isinstance(branch.get("consumer"), str)
            or not isinstance(branch.get("expression"), str)
        ):
            return None
        consumer_id = branch["consumer"]
        consumer = consumers.get(consumer_id)
        if (
            consumer is None
            or consumer.get("kind") != "aggregate"
            or consumer.get("group_by") != []
            or consumer_id in endpoints
        ):
            return None
        config = dataflow_filter_configuration(branch["expression"])
        if config is None:
            simplified = simplify_to_flat_filter(branch["expression"])
            if simplified is not None:
                config = dataflow_filter_configuration(simplified)
        if config is None:
            return None
        endpoints[consumer_id] = (len(endpoints), config, branch["expression"])

    ports = [_port(index) for index in range(len(branches))]
    fork = _fork(node_id, ports, evidence)
    nodes = [fork]
    edges = []
    routes = {}
    for consumer_id, (index, config, expression) in endpoints.items():
        filter_id = f"{node_id}:branch:{index + 1}"
        nodes.append(
            DataFlowNode(
                filter_id,
                "Filter",
                {"filter_config": config, "source_expression": expression},
                "parcial",
                notes=[
                    "Filtro de rama SQL; missing/NULL y precedencia entre ramas requieren "
                    "validación en DataFlow."
                ],
                evidence=list(evidence),
            )
        )
        edges.append(DataFlowEdge(fork.id, filter_id, "(rama)", ports[index]))
        routes[consumer_id] = (filter_id, "DEFAULT")
    return BranchMap(nodes, fork.id, {}, edges, consumers=routes)
