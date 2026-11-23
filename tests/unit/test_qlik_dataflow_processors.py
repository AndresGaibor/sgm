from sgm.compile import compile_project
from sgm.ir.models import Edge, Graph, Operator
from sgm.qlik_dataflow import map_graph


def test_sql_distinct_projects_explicit_simple_columns_and_keeps_sort_dedup_pending():
    source = (
        "proc sql; create table work.out as "
        "select distinct id, label from work.input; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    distinct = next(
        node for node in result.nodes
        if node.kind == "Select fields" and node.params.get("distinct") is True
    )
    assert distinct.status == "parcial"
    assert distinct.params["mode"] == "keep"
    assert distinct.params["names"] == ["id", "label"]
    assert distinct.params["distinct"] is True
    assert distinct.params["input_order"] == ["op00002"]
    assert "missing" in " ".join(distinct.notes).lower()
    assert not any(node.kind == "Pending:derive" for node in result.nodes)

    nodupkey, _ = compile_project(
        {"p.sas": "proc sort data=work.input out=work.out nodupkey; by id; run;"}
    )
    assert any(
        node.kind == "Pending:dedup"
        for node in map_graph(nodupkey["p.sas"].plan.graph).nodes
    )


def test_sql_distinct_star_and_expressions_remain_pending():
    for projection in ("*", "id + 1 as next_id", "id as renamed_id"):
        compiled, _ = compile_project(
            {
                "p.sas": (
                    "proc sql; create table work.out as select distinct "
                    f"{projection} from work.input; quit;"
                )
            }
        )

        result = map_graph(compiled["p.sas"].plan.graph)

        assert any(node.kind == "Pending:dedup" for node in result.nodes)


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


def test_compiled_sql_join_collapses_read_wrappers_to_two_source_inputs():
    graph = Graph()
    for file_id, dataset in (("file_a", "WORK.a"), ("file_b", "WORK.b")):
        graph.add_operator(Operator(file_id, "read_file", {"outputs": [dataset]}))
    graph.add_operator(Operator("read_a", "read", {"dataset": "WORK.a"}))
    graph.add_operator(Operator("read_b", "read", {"dataset": "WORK.b"}))
    graph.add_operator(
        Operator(
            "mapped",
            "map",
            {"steps": [{"kind": "join", "params": {
                "join_type": "inner", "keys": [["a.id", "b.id"]], "sources": ["WORK.b"]
            }}]},
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.out"}))
    for file_id, read_id in (("file_a", "read_a"), ("file_b", "read_b")):
        graph.add_edge(Edge(file_id, read_id, "(interno)"))
        graph.add_edge(Edge(read_id, "mapped", "(interno)"))
        graph.add_edge(Edge(file_id, "mapped", "(interno)"))
    graph.add_edge(Edge("mapped", "target", "WORK.out"))

    result = map_graph(graph)

    join = next(node for node in result.nodes if node.kind == "Join")
    assert join.params["input_order"] == ["file_a", "file_b"]
    assert len([edge for edge in result.edges if edge.dst == join.id]) == 2


def test_sql_order_by_positions_resolve_from_explicit_projection():
    source = (
        "proc sql; create table work.output as select canal, monto from work.input "
        "order by 2 desc, 1; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    sort = next(node for node in result.nodes if node.kind == "Sort")
    assert sort.params["fields"] == [
        {"name": "monto", "order": "descending"},
        {"name": "canal", "order": "ascending"},
    ]


def test_sql_order_by_positions_stay_pending_without_explicit_projection():
    compiled, _ = compile_project(
        {"p.sas": "proc sql; create table work.output as select * from work.input order by 2; quit;"}
    )

    result = map_graph(compiled["p.sas"].plan.graph)

    assert any(node.kind == "Pending:sort" for node in result.nodes)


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


def test_proc_sort_maps_explicit_keys_and_directions_to_partial_sort():
    source = (
        "proc sort data=work.input out=work.output; "
        "by descending first_key second_key descending third_key; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    sort = next(node for node in result.nodes if node.kind == "Sort")
    assert sort.status == "parcial"
    assert sort.params["fields"] == [
        {"name": "first_key", "order": "descending"},
        {"name": "second_key", "order": "ascending"},
        {"name": "third_key", "order": "descending"},
    ]
    assert sort.params["source_params"]["inputs"] == ["WORK.input"]
    assert sort.params["source_params"]["outputs"] == ["WORK.output"]
    assert "missing" in " ".join(sort.notes).lower()
    assert "estabilidad" in " ".join(sort.notes).lower()

    ascending, _ = compile_project(
        {"p.sas": "proc sort data=work.input; by only_key; run;"}
    )
    ascending_sort = next(
        node for node in map_graph(ascending["p.sas"].plan.graph).nodes
        if node.kind == "Sort"
    )
    assert ascending_sort.params["fields"] == [
        {"name": "only_key", "order": "ascending"}
    ]


def test_sql_order_by_maps_with_ascending_default_and_one_input():
    source = (
        "proc sql; create table work.output as select id, label from work.input "
        "order by id desc, label; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    sort = next(node for node in result.nodes if node.kind == "Sort")
    assert sort.params["fields"] == [
        {"name": "id", "order": "descending"},
        {"name": "label", "order": "ascending"},
    ]
    assert len(sort.params["input_order"]) == 1
    assert sort.status == "parcial"


def test_sort_without_simple_keys_or_single_input_stays_pending():
    for by, descending, inputs, predecessor_count in (
        (["_all_"], [False], ["WORK.input"], 0),
        (["id"], [True, False], ["WORK.input"], 0),
        ([1], [False], ["WORK.input"], 0),
        (["id"], [1], ["WORK.input"], 0),
        (["id"], [False], ["WORK.left", "WORK.right"], 0),
        (["id"], [False], [], 0),
        (["id"], [False], [], 2),
    ):
        graph = Graph()
        for index in range(predecessor_count):
            graph.add_operator(Operator(f"source{index}", "read", {}))
        graph.add_operator(
            Operator("sort", "sort", {"by": by, "descending": descending, "inputs": inputs})
        )
        for index in range(predecessor_count):
            graph.add_edge(Edge(f"source{index}", "sort", f"WORK.source{index}"))

        result = map_graph(graph)

        assert result.nodes[-1].kind == "Pending:sort"
