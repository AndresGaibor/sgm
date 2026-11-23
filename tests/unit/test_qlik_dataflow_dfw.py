import pytest

from sgm.compile import compile_project
from sgm.qlik_dataflow import map_graph
from sgm.qlik_dataflow_dfw import serialize_local_dfw, write_local_dfw
from sgm.qlik_dataflow_models import DataFlowEdge, DataFlowGraph, DataFlowNode


def _translated(source):
    compiled, _ = compile_project({"p.sas": source})
    return map_graph(compiled["p.sas"].plan.graph)


def test_local_dfw_serialization_is_deterministic_and_keeps_graph_handles():
    graph = _translated("data work.out; set work.in; keep id name; run;")

    first = serialize_local_dfw(graph)
    second = serialize_local_dfw(graph)

    assert first == second
    assert "SOLO VALIDACION ESTRUCTURAL LOCAL; NO IMPORTABLE" in first["dataflow"]["description"]
    nodes = first["dataflow"]["graph"]["nodes"]
    edges = first["dataflow"]["graph"]["edges"]
    assert [node["type"] for node in nodes] == ["source", "processor", "target"]
    assert nodes[1]["component"]["type"] == "field-selector"
    assert len(edges) == 2
    handles = {
        handle["id"]
        for node in nodes
        for direction in ("incoming", "outgoing")
        for handle in node["handles"].get(direction, [])
    }
    assert all(
        edge["sourceHandle"] in handles and edge["targetHandle"] in handles for edge in edges
    )


def test_local_dfw_rejects_pending_nodes_instead_of_dropping_them():
    graph = _translated("data work.out; set work.in; retain total; run;")

    try:
        serialize_local_dfw(graph)
    except ValueError as error:
        assert "Pending" in str(error)
    else:
        raise AssertionError("un nodo pendiente no debe omitirse del .dfw")


def test_local_dfw_writer_persists_the_serialized_contract(tmp_path):
    graph = _translated("data work.out; set work.in; keep id; run;")

    output = write_local_dfw(graph, tmp_path / "local.dfw")

    assert output.read_text(encoding="utf-8").endswith("\n")
    assert '"dataflow"' in output.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("kind", "params", "processor_type", "config_key", "input_count"),
    [
        ("Filter", {"expression": "amount > 2"}, "filter", "filters", 1),
        (
            "Calculate fields",
            {"fields": [{"name": "total", "expression": "[amount] + 1"}]},
            "calculate-fields",
            "calculateFields",
            1,
        ),
        ("Sort", {"fields": [{"name": "amount", "order": "descending"}]}, "sort", "sortFields", 1),
        (
            "Join",
            {
                "join_type": "left",
                "conditions": [{"left_key": "id", "right_key": "id"}],
                "input_order": ["source0", "source1"],
            },
            "join",
            "conditions",
            2,
        ),
        (
            "Union",
            {"union_all": True, "input_order": ["source0", "source1"]},
            "union",
            "unionAll",
            2,
        ),
        (
            "Aggregate",
            {
                "group_by": ["city"],
                "aggregations": [{"field": "amount", "operation": "Sum", "output": "total"}],
            },
            "aggregate",
            "operations",
            1,
        ),
    ],
)
def test_local_dfw_maps_known_processor_configurations(
    kind, params, processor_type, config_key, input_count
):
    sources = [
        DataFlowNode(f"source{index}", "Source", {}, "pendiente") for index in range(input_count)
    ]
    processor = DataFlowNode("processor", kind, params, "parcial")
    target = DataFlowNode("target", "Target", {}, "pendiente")
    edges = [DataFlowEdge(source.id, processor.id, "internal") for source in sources]
    edges.append(DataFlowEdge(processor.id, target.id, "output"))

    result = serialize_local_dfw(DataFlowGraph([*sources, processor, target], edges))

    nodes = result["dataflow"]["graph"]["nodes"]
    mapped = next(
        node for node in nodes if node["id"] != nodes[0]["id"] and node["type"] == "processor"
    )
    assert mapped["component"]["type"] == processor_type
    assert config_key in mapped["component"]["properties"]["configuration"]


def test_local_dfw_rejects_filter_expressions_outside_the_simple_subset():
    graph = DataFlowGraph(
        [
            DataFlowNode("source", "Source", {}, "pendiente"),
            DataFlowNode(
                "filter", "Filter", {"expression": "amount > 2 AND status='A'"}, "parcial"
            ),
            DataFlowNode("target", "Target", {}, "pendiente"),
        ],
        [DataFlowEdge("source", "filter", "internal"), DataFlowEdge("filter", "target", "output")],
    )

    with pytest.raises(ValueError, match="filter.*Filter.*campo operador literal simple"):
        serialize_local_dfw(graph)
