"""Agregados SQL candidatos y actualización explícita de campos."""

from sgm.compile import compile_project
from sgm.qlik.dataflow.aggregate_sql import sql_aggregate_candidate
from sgm.qlik.dataflow.traduccion import map_graph


def test_sql_count_and_numeric_aggregate_candidates():
    params = {
        "group_by": ["region"],
        "group_outputs": [{"expression": "region", "alias": "region"}],
        "aggregations": [
            {"expression": "COUNT(*)", "alias": "rows"},
            {"expression": "COUNT(DISTINCT amount)", "alias": "unique_amounts"},
            {"expression": "SUM(amount)", "alias": "total"},
        ],
        "output_order": ["region", "rows", "unique_amounts", "total"],
    }
    node = sql_aggregate_candidate("a", params, [], ["source"], None, "read")
    assert node.status == "parcial"
    assert "Count(1)" in node.params["script"]
    assert "Count(DISTINCT If(" in node.params["script"]
    assert "Sum([amount])" in node.params["script"]
    assert sql_aggregate_candidate("a", params, [], ["source"], None, "union") is None


def test_numeric_self_update_uses_temporary_field():
    compiled, _ = compile_project({
        "p.sas": "data work.out; set work.in; value=value+10; run;"
    })
    nodes = map_graph(compiled["p.sas"].plan.graph).nodes
    assert any(n.kind == "Remove fields" and n.params["names"] == ["value"] for n in nodes)
    assert any(n.kind == "Calculate fields" for n in nodes)
