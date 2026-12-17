"""Asignación de puertos según el orden lógico de entradas."""

from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowGraph, DataFlowNode


def test_join_ports_follow_declared_order_even_if_edges_are_reversed():
    nodes = [
        DataFlowNode("a", "Source", {}, "parcial"),
        DataFlowNode("b", "Source", {}, "parcial"),
        DataFlowNode(
            "j", "Join",
            {"input_order": ["b", "a"], "join_type": "inner",
             "conditions": [{"left_key": "id", "right_key": "id"}]},
            "parcial",
        ),
        DataFlowNode("out", "Target", {}, "parcial"),
    ]
    edges = [DataFlowEdge("a", "j", "a"), DataFlowEdge("b", "j", "b"),
             DataFlowEdge("j", "out", "out")]
    doc = serialize_local_dfw(DataFlowGraph(nodes, edges))["dataflow"]["graph"]
    join = next(n for n in doc["nodes"] if n["component"]["type"] == "join")
    handles = {h["type"]: h["id"] for h in join["handles"]["incoming"]}
    assert doc["edges"][0]["targetHandle"] == handles["LOOKUP"]
    assert doc["edges"][1]["targetHandle"] == handles["DEFAULT"]
