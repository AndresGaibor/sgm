from sgm.compile import compile_project
from sgm.ir.models import Column
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import map_graph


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


def test_catt_preserves_leading_blanks_and_removes_trailing_blanks():
    from sgm.qlik.dataflow.expression_concat import cats_expression

    schema = [
        Column("first", "String", source="catalog"),
        Column("second", "String", source="catalog"),
    ]
    assert cats_expression("catt(first, second)", schema) == (
        "RTrim([first]) & RTrim([second])",
        {"first", "second"},
    )


def test_catx_uses_delimiters_only_between_nonblank_fields():
    from sgm.qlik.dataflow.expression_concat import cats_expression

    schema = [
        Column("first", "String", source="catalog"),
        Column("second", "String", source="catalog"),
    ]
    result = cats_expression("catx(',', first, second)", schema)
    assert result is not None
    expression, fields = result
    assert fields == {"first", "second"}
    assert "If(IsNull([first]), '', Trim([first]))" in expression
    assert "If(Len(If(IsNull([second]), '', Trim([second]))) > 0 and " in expression
    assert ", ',', '')" in expression
    assert cats_expression("catx(delimiter, first, second)", schema) is None
    assert cats_expression("catx(',', first, number)", schema) is None


def test_catx_and_catt_serialize_with_proven_schema():
    schema = [
        Column("first", "String", source="catalog"),
        Column("second", "String", source="catalog"),
    ]
    from sgm.qlik.dataflow.expression_concat import cats_expression

    assert cats_expression("cat(first, second)", schema) == (
        "[first] & [second]",
        {"first", "second"},
    )
    for function in ("cat(first, second)", "catt(first, second)", "catx('|', first, second)"):
        source = f"data work.out; set work.in; joined={function}; run;"
        compiled, _ = compile_project({"p.sas": source})
        graph = compiled["p.sas"].plan.graph
        graph.operator("op00001").schema = schema
        mapped = map_graph(graph)
        assert any(node.kind == "Calculate fields" for node in mapped.nodes)
        serialize_local_dfw(mapped)
