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


def test_data_step_map_expands_rename_and_keep_in_order():
    source = "data work.out; set work.in; rename a=b; keep b; run;"
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    before_operators = deepcopy(graph.operators())
    before_edges = graph.edges()

    result = map_graph(graph)

    assert [(node.id, node.kind) for node in result.nodes] == [
        ("op00001", "Source"),
        ("op00004:step:1", "Select fields"),
        ("op00004:step:2", "Select fields"),
        ("w00001", "Target"),
    ]
    rename, select = result.nodes[1:3]
    assert rename.params == {"pairs": [["a", "b"]]}
    assert select.params["mode"] == "keep"
    assert select.params["names"] == ["b"]
    assert [rename.status, select.status] == ["parcial", "parcial"]
    assert all(node.evidence for node in (rename, select))
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("op00001", "op00004:step:1", "(interno)"),
        ("op00004:step:1", "op00004:step:2", "(interno)"),
        ("op00004:step:2", "w00001", "WORK.out"),
    ]
    assert graph.operators() == before_operators
    assert graph.edges() == before_edges


def test_data_step_sequential_derive_assignments_become_calculate_fields():
    source = "data work.out; set work.in; first=value; second=first; run;"
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph

    result = map_graph(graph)

    assert [(node.id, node.kind) for node in result.nodes] == [
        ("op00001", "Source"),
        ("op00002:field:1", "Calculate fields"),
        ("op00002:field:2", "Calculate fields"),
        ("w00001", "Target"),
    ]
    assert [node.params for node in result.nodes[1:3]] == [
        {
            "fields": [{"name": "first", "expression": "[value]"}],
            "source_assignment": {"target": "first", "expression": "value"},
        },
        {
            "fields": [{"name": "second", "expression": "[first]"}],
            "source_assignment": {"target": "second", "expression": "first"},
        },
    ]
    assert [node.status for node in result.nodes[1:3]] == ["parcial", "parcial"]
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("op00001", "op00002:field:1", "(interno)"),
        ("op00002:field:1", "op00002:field:2", "(interno)"),
        ("op00002:field:2", "w00001", "WORK.out"),
    ]


def test_derive_simple_numeric_arithmetic_maps_to_qlik_expression():
    for source_expression, qlik_expression in [
        ("value + 1", "[value] + 1"),
        ("left - right", "[left] - [right]"),
        ("value * 2", "[value] * 2"),
    ]:
        source = (
            "data work.out; set work.in; "
            f"total={source_expression}; run;"
        )
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "total", "expression": qlik_expression}
        ]
        assert derived.params["source_assignment"] == {
            "target": "total",
            "expression": source_expression,
        }
        assert "faltantes" in " ".join(derived.notes).lower()


def test_derive_unverified_arithmetic_forms_stay_pending():
    for expression in ("value / 2", "value + 1.5", "(value + 1) * 2", "value ** 2"):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.status == "pendiente"
        assert derived.params["assignments"] == [
            {"target": "result", "expression": expression}
        ]
        assert "conversor" in " ".join(derived.notes).lower()


def test_derive_inside_fused_map_keeps_following_steps_in_order():
    source = (
        "data work.out; set work.in; copied=value; "
        "rename copied=alias; keep alias; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    assert [(node.id, node.kind) for node in result.nodes] == [
        ("op00001", "Source"),
        ("op00005:step:1", "Calculate fields"),
        ("op00005:step:2", "Select fields"),
        ("op00005:step:3", "Select fields"),
        ("w00001", "Target"),
    ]
    assert [(edge.src, edge.dst) for edge in result.edges] == [
        ("op00001", "op00005:step:1"),
        ("op00005:step:1", "op00005:step:2"),
        ("op00005:step:2", "op00005:step:3"),
        ("op00005:step:3", "w00001"),
    ]


def test_derive_copying_a_field_onto_itself_stays_pending():
    graph = Graph()
    graph.add_operator(
        Operator(
            "derive",
            "derive",
            {"assignments": [{"target": "value", "expression": "value"}]},
        )
    )

    result = map_graph(graph)

    assert result.nodes[0].kind == "Pending:derive"
    assert result.nodes[0].status == "pendiente"


def test_proc_sql_equi_join_maps_to_dataflow_join_with_ordered_inputs():
    for join_type in ("inner", "left", "right", "full"):
        source = (
            "proc sql; create table work.out as select * from work.lefts l "
            f"{join_type} join work.rights r on l.id=r.id; quit;"
        )
        compiled, _ = compile_project({"p.sas": source})

        result = map_graph(compiled["p.sas"].plan.graph)

        assert [(node.id, node.kind) for node in result.nodes] == [
            ("op00001", "Source"),
            ("op00002", "Source"),
            ("op00005:step:1", "Join"),
            ("w00001", "Target"),
        ]
        join = result.nodes[2]
        assert join.status == "parcial"
        assert join.params["join_type"] == join_type
        assert join.params["conditions"] == [
            {"left_key": "id", "right_key": "id"}
        ]
        assert join.params["input_order"] == ["op00001", "op00002"]
        assert join.params["source_params"]["keys"] == [["lefts.id", "rights.id"]]
        assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
            ("op00001", "op00005:step:1", "(interno)"),
            ("op00002", "op00005:step:1", "(interno)"),
            ("op00005:step:1", "w00001", "WORK.out"),
        ]


def test_merge_and_cross_joins_remain_pending():
    for params in (
        {"join_type": "left", "by": ["id"], "sources": ["WORK.left", "WORK.right"],
         "modo": "merge"},
        {"join_type": "cross", "keys": [], "sources": ["WORK.left"]},
        {"join_type": "inner", "keys": [["left.id", "right.id"]],
         "condition": "left.id > right.id"},
        {"join_type": ["inner"], "keys": [["left.id", "right.id"]]},
        {"join_type": "inner", "keys": [["left.id", 1]]},
    ):
        graph = Graph()
        graph.add_operator(Operator("left", "read", {"dataset": "WORK.left"}))
        graph.add_operator(Operator("right", "read", {"dataset": "WORK.right"}))
        graph.add_operator(Operator("join", "join", params))
        graph.add_edge(Edge("left", "join", "WORK.left"))
        graph.add_edge(Edge("right", "join", "WORK.right"))

        mapped = map_graph(graph).nodes[2]

        assert mapped.kind == "Pending:join"
        assert mapped.status == "pendiente"


def test_map_keeps_empty_derive_when_it_carries_declared_fields():
    graph = Graph()
    graph.add_operator(
        Operator(
            "mapped",
            "map",
            {
                "steps": [
                    {
                        "kind": "derive",
                        "params": {"assignments": [], "declared": {"created": ["String", 12]}},
                    }
                ]
            },
        )
    )

    result = map_graph(graph)

    assert result.nodes[0].id == "mapped:step:1"
    assert result.nodes[0].kind == "Pending:derive"
    assert result.nodes[0].params["declared"] == {"created": ["String", 12]}


def test_proc_sql_union_maps_only_matching_explicit_projection_names():
    for operator, union_all in (("union", False), ("union all", True)):
        source = (
            "proc sql; create table work.out as "
            "select id, label from work.lefts "
            f"{operator} select id, label from work.rights; quit;"
        )
        compiled, _ = compile_project({"p.sas": source})

        result = map_graph(compiled["p.sas"].plan.graph)

        union = next(node for node in result.nodes if node.kind == "Union")
        assert union.status == "parcial"
        assert union.params["union_all"] is union_all
        assert union.params["columns"] == ["id", "label"]
        assert union.params["input_order"] == ["op00002", "op00004"]
        assert union.params["source_params"]["all"] is union_all
        assert [(edge.src, edge.dst) for edge in result.edges if edge.dst == union.id] == [
            ("op00002:field:2", union.id),
            ("op00004:field:2", union.id),
        ]


def test_union_with_positional_name_mismatch_or_outer_union_corr_stays_pending():
    for clause, left_projection, right_projection in (
        ("union all", "select id, label from work.lefts", "select label, id from work.rights"),
        ("union all", "select id, label from work.lefts", "select id, description from work.rights"),
        ("union all", "select * from work.lefts", "select * from work.rights"),
        ("outer union corr", "select id, label from work.lefts", "select id, label from work.rights"),
    ):
        source = (
            "proc sql; create table work.out as "
            f"{left_projection} {clause} {right_projection}; quit;"
        )
        compiled, _ = compile_project({"p.sas": source})

        result = map_graph(compiled["p.sas"].plan.graph)

        union = next(node for node in result.nodes if node.kind == "Pending:union")
        assert union.status == "pendiente"


def test_except_intersect_and_data_step_set_union_remain_pending():
    for operation in ("except", "intersect"):
        source = (
            "proc sql; create table work.out as "
            f"select id from work.lefts {operation} select id from work.rights; quit;"
        )
        compiled, _ = compile_project({"p.sas": source})

        result = map_graph(compiled["p.sas"].plan.graph)

        assert any(node.kind == "Pending:union" for node in result.nodes)

    graph = Graph()
    graph.add_operator(Operator("left", "read", {"dataset": "WORK.left"}))
    graph.add_operator(Operator("right", "read", {"dataset": "WORK.right"}))
    graph.add_operator(
        Operator("set", "union", {"sources": ["WORK.left", "WORK.right"], "all": True})
    )
    graph.add_edge(Edge("left", "set", "WORK.left"))
    graph.add_edge(Edge("right", "set", "WORK.right"))

    result = map_graph(graph)

    assert result.nodes[2].kind == "Pending:union"


def test_drop_without_input_schema_stays_pending():
    graph = Graph()
    graph.add_operator(Operator("drop", "select", {"mode": "drop", "names": ["secret"]}))

    result = map_graph(graph)

    assert result.nodes[0].kind == "Select fields"
    assert result.nodes[0].status == "pendiente"
    assert "esquema" in " ".join(result.nodes[0].notes).lower()
    assert result.nodes[0].params["names"] == ["secret"]


def test_unknown_step_inside_linear_map_is_pending_and_keeps_outer_edges():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "mapped",
            "map",
            {"steps": [{"kind": "mystery_step", "params": {"value": 7}}]},
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.output"}))
    graph.add_edge(Edge("source", "mapped", "(interno)"))
    graph.add_edge(Edge("mapped", "target", "WORK.output"))

    result = map_graph(graph)

    pending = next(node for node in result.nodes if node.id == "mapped:step:1")
    assert pending.kind == "Pending:mystery_step"
    assert pending.status == "pendiente"
    assert pending.params == {"value": 7}
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("source", "mapped:step:1", "(interno)"),
        ("mapped:step:1", "target", "WORK.output"),
    ]


def test_branched_map_remains_pending_without_flattening():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(Operator("branched", "map", {"branches": [{"expression": "a > 0"}]}))
    graph.add_edge(Edge("source", "branched", "(interno)"))

    result = map_graph(graph)

    mapped = next(node for node in result.nodes if node.id == "branched")
    assert mapped.kind == "Pending:map"
    assert mapped.status == "pendiente"
    assert mapped.params["branches"] == [{"expression": "a > 0"}]
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("source", "branched", "(interno)")
    ]
