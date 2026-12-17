"""Concatenaciones y configuración macro estática."""

from sgm.compile import compile_project
from sgm.qlik.dataflow.processors import union_node
from sgm.qlik.dataflow.traduccion import map_graph


def test_set_and_outer_union_preserve_duplicates():
    node = union_node("u", {"sources": ["a", "b"], "outputs": ["c"]}, [], ["a", "b"])
    assert node.params["union_all"] is True
    node = union_node(
        "u", {"sources": [], "all": True, "outer_union_corr": True,
              "columns_by_branch": [["id", "x"], ["id", "y"]]}, [], ["a", "b"]
    )
    assert node.params["union_all"] is True
    assert union_node("u", {"sources": ["a"], "by": ["id"]}, [], ["a", "b"]) is None


def test_literal_macro_configuration_is_not_a_data_processor():
    source = """%let producto=ventas;
    proc import datafile='a.csv' out=work.a dbms=csv replace; run;
    data work.b; set work.a; run;
    proc export data=work.b outfile='b.csv' dbms=csv replace; run;"""
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    assert not any(n.kind == "Pending:unsupported" for n in graph.nodes)


def test_outer_union_corr_with_explicit_columns():
    source = """proc sql; create table work.out as
    select id, label from work.lefts outer union corr
    select id, label from work.rights; quit;"""
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    assert any(n.kind == "Union" and n.params["union_all"] for n in graph.nodes)
