from copy import deepcopy

from sgm.compile import compile_project
from sgm.ir.models import Edge, Graph, Operator
from sgm.qlik_dataflow import map_graph


def _compiled_query():
    source = """proc sql;
    create table ventas_resumen as
    select ciudad, sum(total) as ventas
    from ventas
    where total > 100
    group by ciudad;
    quit;"""
    compiled, _ = compile_project({"p.sas": source})
    return compiled["p.sas"].plan.graph


def test_query_maps_to_ordered_dataflow_nodes_with_conservative_statuses():
    graph = _compiled_query()

    result = map_graph(graph)

    assert [(node.id, node.kind) for node in result.nodes] == [
        ("op00001", "Source"),
        ("op00002", "Filter"),
        ("op00003", "Aggregate"),
        ("w00001", "Target"),
    ]
    assert [node.status for node in result.nodes] == [
        "pendiente",
        "parcial",
        "pendiente",
        "pendiente",
    ]
    assert result.nodes[1].params["expression"] == "total > 100"
    assert result.nodes[2].params["group_by"] == ["ciudad"]
    assert result.nodes[2].params["aggregations"] == [
        {"expression": "SUM(total)", "alias": "ventas"}
    ]
    assert result.nodes[3].params["dataset"] == "WORK.ventas_resumen"
    assert len(result.nodes[0].evidence) == 1
    assert len(result.edges) == 3
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("op00001", "op00002", "(interno)"),
        ("op00002", "op00003", "(interno)"),
        ("op00003", "w00001", "WORK.ventas_resumen"),
    ]
    assert "tipo" in " ".join(result.nodes[2].notes).lower()
    assert "validada" in " ".join(result.nodes[1].notes).lower()


def test_unmapped_operator_keeps_two_inputs_and_empty_evidence():
    graph = Graph()
    graph.add_operator(Operator("left", "read", {"dataset": "WORK.left"}))
    graph.add_operator(Operator("right", "read", {"dataset": "WORK.right"}))
    graph.add_operator(Operator("merge", "exec_sql", {"sql": "select ..."}))
    graph.add_edge(Edge("left", "merge", "WORK.left", "hash"))
    graph.add_edge(Edge("right", "merge", "WORK.right"))

    result = map_graph(graph)

    merge = next(node for node in result.nodes if node.id == "merge")
    assert merge.kind == "Pending:exec_sql"
    assert merge.status == "pendiente"
    assert merge.evidence == []
    assert merge.notes
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("left", "merge", "WORK.left"),
        ("right", "merge", "WORK.right"),
    ]


def test_mapping_does_not_mutate_the_ir_graph():
    graph = _compiled_query()
    before_operators = deepcopy(graph.operators())
    before_edges = graph.edges()

    map_graph(graph)

    assert graph.operators() == before_operators
    assert graph.edges() == before_edges


def test_empty_evidence_is_preserved_without_assumptions():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))

    result = map_graph(graph)

    assert result.nodes[0].evidence == []
