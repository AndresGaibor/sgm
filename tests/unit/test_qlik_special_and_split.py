"""Funciones y distribución explícita de filas en DataFlow."""

from sgm.compile import compile_project
from sgm.qlik.dataflow.expression_special import special_expression
from sgm.qlik.dataflow.traduccion import map_graph


def test_special_expressions_are_bounded():
    assert special_expression("datepart(dt)") == ("Floor([dt] / 86400)", {"dt"})
    assert special_expression("missing(x)")[1] == {"x"}
    assert "SubField(" in special_expression("scan(text, 2)")[0]
    expression, fields = special_expression("input(amount, 8.2)")
    assert fields == {"amount"}
    assert "10 ^ 2" in expression and "Index(" in expression
    assert special_expression("scan(text, 0)") is None
    assert special_expression("input(amount, best32.)") is None


def test_scaled_input_and_default_scan_are_partial():
    for expression in ("INPUT(importe, 8.2)", "SCAN(text, 2)"):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})
        node = map_graph(compiled["p.sas"].plan.graph).nodes[1]
        assert node.kind == "Calculate fields"
        assert node.status == "parcial"


def test_output_to_multiple_datasets_uses_distinct_ports():
    source = """data work.a work.b; set work.input;
    if value > 0 then output work.a work.b; run;"""
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    fork = next(node for node in graph.nodes if node.kind == "Fork")
    edges = [edge for edge in graph.edges if edge.src == fork.id]
    assert {edge.src_port for edge in edges} == {"DEFAULT", "OPTIONAL_1"}
    assert any(node.kind == "Filter" for node in graph.nodes)
