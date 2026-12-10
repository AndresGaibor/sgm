"""Bajada acotada de salidas condicionales SAS a rutas DataFlow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik_dataflow_conditionals import dataflow_filter_configuration
from sgm.qlik_dataflow_models import DataFlowEdge, DataFlowNode


@dataclass
class BranchMap:
    nodes: list[DataFlowNode]
    entry: str | None
    outputs: dict[str, tuple[str, str]]
    edges: list[DataFlowEdge]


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
    destinations = []
    for index, branch in enumerate(branches):
        if not isinstance(branch, dict) or branch.get("continue"):
            return None
        branch_outputs = branch.get("outputs")
        if (
            not isinstance(branch_outputs, list)
            or not branch_outputs
            or not all(isinstance(item, str) and item for item in branch_outputs)
            or len({item.casefold() for item in branch_outputs}) != len(branch_outputs)
        ):
            return None
        expression = branch.get("expression")
        config = None if expression is None else dataflow_filter_configuration(expression)
        if expression is not None and config is None:
            return None
        lowered.append((index, expression, config, branch_outputs))
        destinations.extend(branch_outputs)

    if (
        len({item.casefold() for item in destinations}) != len(destinations)
        or {item.casefold() for item in destinations} != {item.casefold() for item in outputs}
    ):
        return None

    conditional = [expression is not None for _, expression, _, _ in lowered]
    if any(conditional) and not all(conditional):
        return None
    if not any(conditional):
        if len(lowered) == 1 and len(outputs) == 1:
            return BranchMap([], None, {}, [])
        if len(outputs) > 10:
            return None
        fork = _fork(node_id, [_port(index) for index in range(len(outputs))], evidence)
        return BranchMap(
            [fork],
            fork.id,
            {
                dataset.casefold(): (fork.id, _port(index))
                for index, dataset in enumerate(outputs)
            },
            [],
        )

    nodes = []
    edges = []
    branch_fork = _fork(node_id, [_port(index) for index in range(len(lowered))], evidence)
    entry = branch_fork.id
    if len(lowered) > 1:
        nodes.append(branch_fork)
    routes = {}
    for route_index, (branch_index, expression, config, branch_outputs) in enumerate(lowered):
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
        if len(lowered) > 1:
            edges.append(
                DataFlowEdge(branch_fork.id, filter_id, "(rama)", _port(route_index))
            )
        if len(branch_outputs) == 1:
            routes[branch_outputs[0].casefold()] = (filter_id, "DEFAULT")
            continue

        output_fork_id = f"{filter_id}:outputs"
        output_fork = _fork(
            output_fork_id, [_port(index) for index in range(len(branch_outputs))], evidence
        )
        nodes.append(output_fork)
        edges.append(DataFlowEdge(filter_id, output_fork_id, "(salidas)"))
        for output_index, dataset in enumerate(branch_outputs):
            routes[dataset.casefold()] = (output_fork_id, _port(output_index))

    if len(lowered) == 1:
        entry = nodes[0].id
    return BranchMap(nodes, entry, routes, edges)
