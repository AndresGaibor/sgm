from sgm.compile import compile_project
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import map_graph


def test_chained_sql_joins_preserve_inputs_and_projection():
    source = """
    proc sql;
    create table work.result as
    select a.id, b.name, c.zone
    from work.sales a
    inner join work.clients b on a.client=b.client
    inner join work.zones c on b.zone_id=c.zone_id;
    quit;
    """
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)
    joins = [node for node in graph.nodes if node.kind == "Join"]
    assert len(joins) == 2
    for join in joins:
        incoming = {edge.src for edge in graph.edges if edge.dst == join.id}
        assert incoming == set(join.params["input_order"])
        assert len(incoming) == 2
    assert not any(node.kind.startswith("Pending:") for node in graph.nodes)
    assert serialize_local_dfw(graph)["dataflow"]["graph"]["nodes"]
