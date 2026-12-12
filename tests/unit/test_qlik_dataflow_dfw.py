import pytest

from sgm.compile import compile_project
from sgm.ir.models import Column, Edge, Graph, Operator
from sgm.qlik.dataflow.dfw import serialize_local_dfw, write_local_dfw
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowGraph, DataFlowNode
from sgm.qlik.dataflow.traduccion import map_graph


def _translated(source):
    compiled, _ = compile_project({"p.sas": source})
    return map_graph(compiled["p.sas"].plan.graph)


def test_local_dfw_serialization_is_deterministic_and_keeps_graph_handles():
    graph = _translated("data work.out; set work.in; keep id name; run;")

    first = serialize_local_dfw(graph)
    second = serialize_local_dfw(graph)

    assert first == second
    assert "SOLO VALIDACION ESTRUCTURAL LOCAL; NO IMPORTABLE" in first["dataflow"]["description"]
    nodes = first["dataflow"]["graph"]["nodes"]
    edges = first["dataflow"]["graph"]["edges"]
    assert [node["type"] for node in nodes] == ["source", "processor", "target"]
    assert nodes[1]["component"]["type"] == "field-selector"
    assert len(edges) == 2
    handles = {
        handle["id"]
        for node in nodes
        for direction in ("incoming", "outgoing")
        for handle in node["handles"].get(direction, [])
    }
    assert all(
        edge["sourceHandle"] in handles and edge["targetHandle"] in handles for edge in edges
    )


def test_local_dfw_serializes_sql_projection_and_alias_as_field_selector():
    graph = _translated(
        "proc sql; create table work.out as select b, a as renamed from work.in; quit;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "field-selector"
    selectors = processor["component"]["properties"]["configuration"]["selectors"]
    assert [(item["field"], item["output"]) for item in selectors] == [
        ("b", ""),
        ("a", "renamed"),
    ]


def test_local_dfw_serializes_qualified_sql_field_as_field_selector():
    graph = _translated(
        "proc sql; create table work.out as select input.amount as renamed from work.input; quit;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "field-selector"
    selectors = processor["component"]["properties"]["configuration"]["selectors"]
    assert [(item["field"], item["output"]) for item in selectors] == [("amount", "renamed")]


def test_local_dfw_serializes_left_field_as_calculated_field():
    graph = _translated("data work.out; set work.in; result=left(text); run;")

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == (
        "LTrim([text]) & Repeat(' ', Len([text]) - Len(LTrim([text])))"
    )


def test_local_dfw_serializes_trimn_as_calculated_field():
    graph = _translated("data work.out; set work.in; result=trimn(text); run;")

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == "RTrim([text])"


def test_local_dfw_serializes_unary_numeric_function_as_calculate_fields():
    graph = _translated("data work.out; set work.in; result=sqrt(value); run;")

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == "Sqrt([value])"


def test_local_dfw_serializes_datdif_actual_day_basis_as_calculate_fields():
    graph = _translated(
        "data work.out; set work.in; result=datdif(start_date, end_date, 'ACT/ACT'); run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == "[end_date] - [start_date]"


def test_local_dfw_serializes_intck_week_boundary_expression():
    graph = _translated(
        "data work.out; set work.in; result=intck('week', start_date, end_date); run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == (
        "(WeekStart([end_date] + 21916, 0, 6) "
        "- WeekStart([start_date] + 21916, 0, 6)) / 7"
    )


def test_local_dfw_serializes_yrdif_fixed_year_basis():
    graph = _translated(
        "data work.out; set work.in; result=yrdif(start_date, end_date, 'ACT/365'); run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "calculate-fields"
    calculated = processor["component"]["properties"]["configuration"]["calculateFields"]
    assert calculated[0]["expressionStatement"] == "([end_date] - [start_date]) / 365"


def test_local_dfw_serializes_yrdif_act_act_calendar_expression():
    graph = _translated(
        "data work.out; set work.in; result=yrdif(start_date, end_date, 'ACT/ACT'); run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    expression = processor["component"]["properties"]["configuration"]["calculateFields"][0][
        "expressionStatement"
    ]
    assert processor["component"]["type"] == "calculate-fields"
    assert "MakeDate(" in expression
    assert "Floor(" in expression


def test_local_dfw_serializes_30_360_end_of_month_expression():
    graph = _translated(
        "data work.out; set work.in; result=yrdif(start_date, end_date, '30/360'); run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    expression = processor["component"]["properties"]["configuration"]["calculateFields"][0][
        "expressionStatement"
    ]
    assert processor["component"]["type"] == "calculate-fields"
    assert "MonthEnd(" in expression
    assert expression.endswith(" / 360")


def test_local_dfw_rejects_pending_nodes_instead_of_dropping_them():
    graph = _translated("data work.out; set work.in; retain total; run;")

    try:
        serialize_local_dfw(graph)
    except ValueError as error:
        assert "Pending" in str(error)
    else:
        raise AssertionError("un nodo pendiente no debe omitirse del .dfw")


def test_local_dfw_writer_persists_the_serialized_contract(tmp_path):
    graph = _translated("data work.out; set work.in; keep id; run;")

    output = write_local_dfw(graph, tmp_path / "local.dfw")

    assert output.read_text(encoding="utf-8").endswith("\n")
    assert '"dataflow"' in output.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "expression",
    [
        "ifn(cond, yes, no)",
        "ifn(cond, yes, no, missing)",
        "ifc(cond, yes, no)",
        "ifc(cond, yes, no, missing)",
    ],
)
def test_ifn_ifc_expressions_are_serialized_in_local_dfw(expression):
    graph = _translated(
        f"data work.out; set work.in; result={expression}; run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    config = processor["component"]["properties"]["configuration"]
    assert processor["component"]["type"] == "calculate-fields"
    assert config["calculateFields"][0]["expressionStatement"].startswith(
        "If(IsNull([cond]),"
    )


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        (
            "int(value)",
            "If(Fabs([value] - Round([value])) <= 0.000000000001, "
            "Round([value]), If([value] >= 0, Floor([value]), Ceil([value])))",
        ),
        (
            "translate(text, 'xy', 'ab')",
            "Replace(Replace([text], 'b', 'y'), 'a', 'x')",
        ),
    ],
)
def test_int_translate_expressions_are_serialized_in_local_dfw(expression, expected):
    graph = _translated(
        f"data work.out; set work.in; result={expression}; run;"
    )

    document = serialize_local_dfw(graph)

    processor = document["dataflow"]["graph"]["nodes"][1]
    config = processor["component"]["properties"]["configuration"]
    assert processor["component"]["type"] == "calculate-fields"
    assert config["calculateFields"][0]["expressionStatement"] == expected


@pytest.mark.parametrize(
    ("kind", "params", "processor_type", "config_key", "input_count"),
    [
        ("Filter", {"expression": "amount > 2"}, "filter", "filters", 1),
        (
            "Calculate fields",
            {"fields": [{"name": "total", "expression": "[amount] + 1"}]},
            "calculate-fields",
            "calculateFields",
            1,
        ),
        ("Sort", {"fields": [{"name": "amount", "order": "descending"}]}, "sort", "sortFields", 1),
        (
            "Join",
            {
                "join_type": "left",
                "conditions": [{"left_key": "id", "right_key": "id"}],
                "input_order": ["source0", "source1"],
            },
            "join",
            "conditions",
            2,
        ),
        (
            "Union",
            {"union_all": True, "input_order": ["source0", "source1"]},
            "union",
            "unionAll",
            2,
        ),
        (
            "Aggregate",
            {
                "group_by": ["city"],
                "aggregations": [{"field": "amount", "operation": "Sum", "output": "total"}],
            },
            "aggregate",
            "operations",
            1,
        ),
    ],
)
def test_local_dfw_maps_known_processor_configurations(
    kind, params, processor_type, config_key, input_count
):
    sources = [
        DataFlowNode(f"source{index}", "Source", {}, "pendiente") for index in range(input_count)
    ]
    processor = DataFlowNode("processor", kind, params, "parcial")
    target = DataFlowNode("target", "Target", {}, "pendiente")
    edges = [DataFlowEdge(source.id, processor.id, "internal") for source in sources]
    edges.append(DataFlowEdge(processor.id, target.id, "output"))

    result = serialize_local_dfw(DataFlowGraph([*sources, processor, target], edges))

    nodes = result["dataflow"]["graph"]["nodes"]
    mapped = next(
        node for node in nodes if node["id"] != nodes[0]["id"] and node["type"] == "processor"
    )
    assert mapped["component"]["type"] == processor_type
    assert config_key in mapped["component"]["properties"]["configuration"]


def test_local_dfw_rejects_filter_expressions_outside_the_simple_subset():
    graph = DataFlowGraph(
        [
            DataFlowNode("source", "Source", {}, "pendiente"),
            DataFlowNode(
                "filter", "Filter", {"expression": "amount > 2 AND status='A'"}, "parcial"
            ),
            DataFlowNode("target", "Target", {}, "pendiente"),
        ],
        [DataFlowEdge("source", "filter", "internal"), DataFlowEdge("filter", "target", "output")],
    )

    with pytest.raises(ValueError, match="filter.*Filter.*campo operador literal simple"):
        serialize_local_dfw(graph)


def test_schema_aware_rename_serializes_every_column_to_preserve_the_input():
    graph = Graph()
    graph.add_operator(
        Operator(
            "source",
            "read",
            {"dataset": "WORK.input"},
            schema=[Column("id"), Column("old_name"), Column("label")],
        )
    )
    graph.add_operator(
        Operator(
            "mapped",
            "map",
            {"steps": [{"kind": "rename", "params": {"pairs": [["old_name", "new_name"]]}}]},
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.output"}))
    graph.add_edge(Edge("source", "mapped", "WORK.input"))
    graph.add_edge(Edge("mapped", "target", "WORK.output"))

    document = serialize_local_dfw(map_graph(graph))

    processor = document["dataflow"]["graph"]["nodes"][1]
    selectors = processor["component"]["properties"]["configuration"]["selectors"]
    assert [(field["field"], field["output"]) for field in selectors] == [
        ("id", ""),
        ("old_name", "new_name"),
        ("label", ""),
    ]


def test_schema_aware_drop_serializes_the_complement_of_dropped_columns():
    graph = Graph()
    graph.add_operator(
        Operator(
            "source",
            "read",
            {"dataset": "WORK.input"},
            schema=[Column("id"), Column("secret"), Column("label")],
        )
    )
    graph.add_operator(Operator("drop", "select", {"mode": "drop", "names": ["secret"]}))
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.output"}))
    graph.add_edge(Edge("source", "drop", "WORK.input"))
    graph.add_edge(Edge("drop", "target", "WORK.output"))

    document = serialize_local_dfw(map_graph(graph))

    selectors = document["dataflow"]["graph"]["nodes"][1]["component"]["properties"]
    selectors = selectors["configuration"]["selectors"]
    assert [field["field"] for field in selectors] == ["id", "label"]


def test_file_import_filter_export_generates_only_local_placeholders():
    source = """proc import datafile='LOCAL_INPUT.csv' out=work.input dbms=csv replace;
    getnames=yes; run;
    data work.filtered; set work.input; where amount >= 10; run;
    proc export data=work.filtered outfile='LOCAL_OUTPUT.csv' dbms=csv replace; run;"""
    graph = _translated(source)

    document = serialize_local_dfw(graph)
    emitted = str(document)

    assert [node.kind for node in graph.nodes] == ["Source", "Filter", "Target"]
    assert "LOCAL_ONLY" in emitted
    assert "LOCAL_INPUT.csv" not in emitted
    assert "LOCAL_OUTPUT.csv" not in emitted


def test_schema_less_drop_uses_observed_field_remover_configuration():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(Operator("drop", "select", {"mode": "drop", "names": ["secret"]}))
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.output"}))
    graph.add_edge(Edge("source", "drop", "WORK.input"))
    graph.add_edge(Edge("drop", "target", "WORK.output"))

    document = serialize_local_dfw(map_graph(graph))

    processor = document["dataflow"]["graph"]["nodes"][1]
    assert processor["component"]["type"] == "field-remover"
    assert processor["component"]["properties"]["configuration"] == {
        "selectors": [{"$path_name": "secret", "path": "secret", "selected": True}],
        "$state": "CONFIGURED",
    }


def test_local_dfw_serializes_minimum_and_maximum_aggregations():
    params = {
        "group_by": ["city"],
        "aggregations": [
            {"field": "amount", "operation": "Minimum", "output": "minimo"},
            {"field": "amount", "operation": "Maximum", "output": "maximo"},
        ],
    }
    sources = [DataFlowNode("source0", "Source", {}, "pendiente")]
    processor = DataFlowNode("processor", "Aggregate", params, "parcial")
    target = DataFlowNode("target", "Target", {}, "pendiente")
    edges = [
        DataFlowEdge("source0", "processor", "internal"),
        DataFlowEdge("processor", "target", "output"),
    ]

    result = serialize_local_dfw(DataFlowGraph([*sources, processor, target], edges))

    nodes = result["dataflow"]["graph"]["nodes"]
    mapped = next(node for node in nodes if node["id"] != nodes[0]["id"] and node["type"] == "processor")
    operations = mapped["component"]["properties"]["configuration"]["operations"]
    assert [item["operation"] for item in operations] == ["MIN", "MAX"]
