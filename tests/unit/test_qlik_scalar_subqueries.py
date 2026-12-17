from sgm.compile import compile_project
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import map_graph


def test_scalar_count_subqueries_preserve_multiple_inputs():
    source = """
    data work.valid; set work.raw; where amount > 0; run;
    data work.invalid; set work.raw; where amount <= 0; run;
    proc sql;
    create table work.summary as
    select count(*) as total,
      (select count(*) from work.valid) as validos,
      count(*) - (select count(*) from work.valid)
        - (select count(*) from work.invalid) as diferencia
    from work.raw;
    quit;
    """
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    node = next(n for n in graph.nodes if "SGM_SCALAR_" in n.params.get("script", ""))
    assert len(node.params["input_order"]) == 3
    assert {e.src for e in graph.edges if e.dst == node.id} == set(node.params["input_order"])
    assert "[SGM_COUNT_0] - [SGM_COUNT_1] - [SGM_COUNT_2]" in node.params["script"]
    assert serialize_local_dfw(graph)["dataflow"]["graph"]["nodes"]


def test_correlated_or_filtered_subquery_is_rejected():
    source = """
    proc sql;
    create table work.summary as
    select (select count(*) from work.valid where x > 0) as total from work.raw;
    quit;
    """
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    assert not any("SGM_SCALAR_" in n.params.get("script", "") for n in graph.nodes)
