"""Proyecciones SQL calificadas después de un filtro."""

from sgm.compile import compile_project
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import _projection_field, map_graph


def test_qualified_filtered_projection():
    source = """proc import datafile='a.csv' out=work.ventas dbms=csv replace; run;
    proc sql; create table work.resultado as
    select ventas.id from work.ventas where importe > 10; quit;
    proc export data=work.resultado outfile='b.csv' dbms=csv replace; run;"""
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    assert any(node.kind == "Select fields" for node in graph.nodes)
    serialize_local_dfw(graph)


def test_qualified_projection_rejects_unrelated_source():
    assert _projection_field("otra.id", "work.ventas") is None
    assert _projection_field("ventas.id", "work.ventas") == "id"
