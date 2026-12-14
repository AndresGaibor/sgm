from sgm.compile import compile_project
from sgm.ir.models import Column
from sgm.qlik_dataflow import map_graph
from sgm.qlik_dataflow_dfw import serialize_local_dfw


def _mapped_cats(schema):
    source = "data work.out; set work.in; joined=cats(first, second); run;"
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = schema
    return map_graph(graph)


def test_cats_maps_only_proven_character_fields_and_serializes():
    result = _mapped_cats(
        [
            Column("first", "String", source="catalog"),
            Column("second", "String", source="file_header"),
        ]
    )

    derived = next(node for node in result.nodes if node.kind == "Calculate fields")

    assert derived.params["fields"] == [
        {"name": "joined", "expression": "Trim([first]) & Trim([second])"}
    ]
    serialized = serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    assert any(node["component"]["type"] == "calculate-fields" for node in serialized)


def test_cats_stays_pending_without_demonstrated_character_types():
    for schema in (
        None,
        [
            Column("first", "String", source="unknown"),
            Column("second", "String", source="catalog"),
        ],
        [
            Column("first", "String", source="catalog"),
            Column("second", "Double", source="catalog"),
        ],
    ):
        result = _mapped_cats(schema)

        assert any(node.kind == "Pending:derive" for node in result.nodes)
