from copy import deepcopy
from pathlib import Path

import pytest

from sgm.compile import compile_project
from sgm.ir.models import Column, Edge, Graph, Operator
from sgm.qlik.dataflow.boolean import simplify_to_flat_filter
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import map_graph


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
        ("op00003", "Script"),
        ("w00001", "Target"),
    ]
    assert [node.status for node in result.nodes] == [
        "pendiente",
        "parcial",
        "parcial",
        "pendiente",
    ]
    assert result.nodes[1].params["expression"] == "total > 100"
    assert "Group By [ciudad]" in result.nodes[2].params["script"]
    assert "Sum([total]) as [ventas]" in result.nodes[2].params["script"]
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


def test_sql_simple_projection_maps_ordered_fields_and_aliases():
    source = "proc sql; create table work.out as select b, a as renamed from work.in; quit;"
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    projection = next(node for node in result.nodes if node.id.startswith("op00002"))
    assert projection.kind == "Select fields"
    assert projection.status == "parcial"
    assert projection.params["mode"] == "keep"
    assert projection.params["names"] == ["b", "a"]
    assert projection.params["pairs"] == [["a", "renamed"]]
    assert projection.evidence


def test_sql_single_source_qualified_projection_maps_when_qualifier_matches_dataset():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "projection",
            "derive",
            {
                "assignments": [
                    {"target": "renamed", "expression": "INPUT.amount", "origin": "columna"}
                ]
            },
            origin="proc_sql_work",
        )
    )
    graph.add_edge(Edge("source", "projection", "WORK.input"))

    projection = next(node for node in map_graph(graph).nodes if node.id == "projection")

    assert projection.kind == "Select fields"
    assert projection.status == "parcial"
    assert projection.params["names"] == ["amount"]
    assert projection.params["pairs"] == [["amount", "renamed"]]
    assert projection.evidence == []


def test_sql_single_source_qualified_projection_rejects_unresolved_qualifier():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "projection",
            "derive",
            {
                "assignments": [
                    {"target": "amount", "expression": "alias.amount", "origin": "columna"}
                ]
            },
            origin="proc_sql_work",
        )
    )
    graph.add_edge(Edge("source", "projection", "WORK.input"))

    projection = next(node for node in map_graph(graph).nodes if node.id == "projection")

    assert projection.kind == "Pending:derive"


def test_sql_projection_keeps_existing_calculation_and_data_step_mappings():
    sql, _ = compile_project(
        {
            "p.sas": "proc sql; create table work.out as select amount + 1 as total from work.in; quit;"
        }
    )
    data_step, _ = compile_project({"p.sas": "data work.out; set work.in; amount=amount; run;"})

    sql_nodes = map_graph(sql["p.sas"].plan.graph).nodes
    data_step_nodes = map_graph(data_step["p.sas"].plan.graph).nodes

    assert next(node for node in sql_nodes if node.id == "op00002").kind == "Calculate fields"
    assert next(node for node in data_step_nodes if node.id == "op00002").kind == "Pending:derive"


def test_left_simple_field_moves_leading_blanks_to_the_end_and_preserves_length():
    source = "data work.out; set work.in; result=left(text); run;"
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "LTrim([text]) & Repeat(' ', Len([text]) - Len(LTrim([text])))",
        }
    ]


def test_left_compound_argument_remains_pending():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=left(upcase(text)); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_trimn_simple_field_maps_to_rtrim_as_partial():
    compiled, _ = compile_project({"p.sas": "data work.out; set work.in; result=trimn(text); run;"})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [{"name": "result", "expression": "RTrim([text])"}]


def test_trimn_compound_argument_remains_pending():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=trimn(upcase(text)); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_ifn_three_simple_arguments_maps_missing_to_false_branch():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=ifn(cond, yes, no); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "If(IsNull([cond]), [no], If([cond], [yes], [no]))",
        }
    ]


def test_ifn_four_simple_arguments_maps_explicit_missing_branch():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=ifn(cond, yes, no, missing); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "If(IsNull([cond]), [missing], If([cond], [yes], [no]))",
        }
    ]


def test_ifc_three_and_four_simple_arguments_map_with_missing_semantics():
    for arguments, missing in [
        ("cond, yes, no", "[no]"),
        ("cond, yes, no, missing", "[missing]"),
    ]:
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result=ifc({arguments}); run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {
                "name": "result",
                "expression": f"If(IsNull([cond]), {missing}, If([cond], [yes], [no]))",
            }
        ]


def test_ifn_and_ifc_compound_arguments_remain_pending():
    for expression in ("ifn(cond + offset, yes, no)", "ifc(cond, upcase(yes), no)"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        assert map_graph(compiled["p.sas"].plan.graph).nodes[1].kind == "Pending:derive"


def test_int_simple_field_maps_toward_zero_and_keeps_sas_fuzz_tolerance():
    compiled, _ = compile_project({"p.sas": "data work.out; set work.in; result=int(value); run;"})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": (
                "If(Fabs([value] - Round([value])) <= 0.000000000001, "
                "Round([value]), If([value] >= 0, Floor([value]), Ceil([value])))"
            ),
        }
    ]


def test_int_compound_argument_remains_pending():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=int(value + offset); run;"}
    )

    assert map_graph(compiled["p.sas"].plan.graph).nodes[1].kind == "Pending:derive"


def test_translate_simple_disjoint_ascii_lists_maps_to_ordered_replaces():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=translate(text, 'xy', 'ab'); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "Replace(Replace([text], 'b', 'y'), 'a', 'x')",
        }
    ]


def test_translate_overlapping_unequal_or_compound_arguments_remain_pending():
    for expression in (
        "translate(text, 'ab', 'ba')",
        "translate(text, 'a', 'bc')",
        "translate(upcase(text), 'xy', 'ab')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        assert map_graph(compiled["p.sas"].plan.graph).nodes[1].kind == "Pending:derive"


def test_sql_projection_with_multiple_inputs_is_not_reclassified_as_field_selection():
    graph = Graph()
    graph.add_operator(Operator("left", "read", {"dataset": "WORK.left"}))
    graph.add_operator(Operator("right", "read", {"dataset": "WORK.right"}))
    graph.add_operator(
        Operator(
            "projection",
            "derive",
            {"assignments": [{"target": "id", "expression": "id", "origin": "columna"}]},
            origin="proc_sql_work",
        )
    )
    graph.add_edge(Edge("left", "projection", "WORK.left"))
    graph.add_edge(Edge("right", "projection", "WORK.right"))

    result = map_graph(graph)

    assert next(node for node in result.nodes if node.id == "projection").kind != "Select fields"


def test_sql_projection_with_repeated_names_keeps_existing_mapping_path():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "projection",
            "derive",
            {
                "assignments": [
                    {"target": "value", "expression": "left", "origin": "columna"},
                    {"target": "value", "expression": "right", "origin": "columna"},
                ]
            },
            origin="proc_sql_work",
        )
    )
    graph.add_edge(Edge("source", "projection", "WORK.input"))

    result = map_graph(graph)

    assert all(node.kind != "Select fields" for node in result.nodes)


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
    assert [rename.status, select.status] == ["pendiente", "parcial"]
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
        source = f"data work.out; set work.in; total={source_expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "total", "expression": qlik_expression}]
        assert derived.params["source_assignment"] == {
            "target": "total",
            "expression": source_expression,
        }
        assert "faltantes" in " ".join(derived.notes).lower()


def test_derive_maps_signed_integer_literal_assignments():
    for literal in ("0", "1", "-4", "+12"):
        expression = f"data work.out; set work.in; result={literal}; run;"
        compiled, _ = compile_project({"p.sas": expression})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": literal}]
        assert derived.params["source_assignment"] == {
            "target": "result",
            "expression": literal,
        }
        assert derived.evidence


def test_derive_keeps_decimal_literal_assignment_pending():
    compiled, _ = compile_project({"p.sas": "data work.out; set work.in; result=1.5; run;"})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"
    assert derived.params["assignments"] == [{"target": "result", "expression": "1.5"}]


def test_derive_maps_conditional_integer_assignment():
    source = "data work.out; set work.in; if value > 2000 then flag=1; else flag=0; run;"
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [{"name": "flag", "expression": "If([value] > 2000, 1, 0)"}]
    assert derived.params["source_assignment"] == {
        "target": "flag",
        "expression": "1",
        "conditional": {"condition": "value > 2000", "otherwise": "0"},
    }
    assert derived.evidence
    serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))


def test_derive_keeps_conditional_integer_assignment_with_compound_condition_pending():
    source = (
        "data work.out; set work.in; if value > 2000 and active=1 then flag=1; else flag=0; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_derive_maps_character_in_list_with_case_sensitive_match():
    source = (
        "data work.out; set work.in; "
        "if tipo_doc in ('PA', 'CE') then result='EXT'; else result='NAL'; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "If(If(IsNull([tipo_doc]), 0, "
            "Match(RTrim([tipo_doc]), 'PA', 'CE') > 0), 'EXT', 'NAL')",
        }
    ]
    assert "IN" in derived.params["source_assignment"]["conditional"]["condition"].upper()
    assert "missing" in " ".join(derived.notes).lower()
    serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))


def test_derive_maps_not_in_list_with_null_as_missing_and_rejects_other_forms():
    source = (
        "data work.out; set work.in; "
        "if tipo_cta not in ('01', '02', '03') then result='INVALIDO'; "
        "else result='VALIDO'; run;"
    )
    compiled, _ = compile_project({"p.sas": source})
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {
            "name": "result",
            "expression": "If(If(IsNull([tipo_cta]), 1, "
            "Match(RTrim([tipo_cta]), '01', '02', '03') = 0), 'INVALIDO', 'VALIDO')",
        }
    ]

    for condition in (
        "tipo_doc in ('PA', 'CE', 'OTRO', 'MAS', 'SEIS', 'SIETE')",
        "tipo_doc in (1, 2)",
        "tipo_doc not in ('')",
    ):
        unsupported, _ = compile_project(
            {
                "p.sas": f"data work.out; set work.in; if {condition} then result=1; "
                "else result=0; run;"
            }
        )
        node = map_graph(unsupported["p.sas"].plan.graph).nodes[1]
        assert node.kind == "Pending:derive"


def test_derive_maps_safe_text_literal_and_rejects_unsafe_literals():
    for literal in ("'SI'", '"NO"', "'TIPO DOC INVALIDO'"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={literal}; run;"}
        )
        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
        expected = literal[1:-1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": f"'{expected}'"}]
        assert derived.params["source_assignment"]["expression"] == literal

    for literal in ("''", "'O''NEIL'", "'é'", "'&ANIO.'", "' padded '"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={literal}; run;"}
        )
        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
        assert derived.kind == "Pending:derive"
        assert derived.status == "pendiente"


def test_derive_respects_declared_string_length_for_text_literal_assignment():
    fits, _ = compile_project(
        {"p.sas": "data work.out; set work.in; length result $ 2; result='SI'; run;"}
    )
    derived = map_graph(fits["p.sas"].plan.graph).nodes[1]
    assert derived.kind == "Calculate fields"

    truncated, _ = compile_project(
        {"p.sas": "data work.out; set work.in; length result $ 1; result='SI'; run;"}
    )
    derived = map_graph(truncated["p.sas"].plan.graph).nodes[1]
    assert derived.kind == "Pending:derive"


def test_derive_maps_nested_text_branches_with_declared_string_length():
    source = (
        "data work.out; set work.in; length nivel $ 5; "
        "if saldo >= 2000 then nivel='ALTO'; "
        "else if saldo >= 500 then nivel='MEDIO'; else nivel='BAJO'; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "nivel",
            "expression": "If([saldo] >= 2000, 'ALTO', If([saldo] >= 500, 'MEDIO', 'BAJO'))",
        }
    ]
    assert derived.params["source_assignment"]["conditional"]["branches"] == [
        {"condition": "saldo >= 2000", "expression": "'ALTO'"},
        {"condition": "saldo >= 500", "expression": "'MEDIO'"},
    ]
    serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))


def test_derive_keeps_text_branches_pending_when_declared_string_is_too_short():
    source = (
        "data work.out; set work.in; length nivel $ 3; "
        "if saldo >= 2000 then nivel='ALTO'; "
        "else if saldo >= 500 then nivel='MEDIO'; else nivel='BAJO'; run;"
    )
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_derive_keeps_text_branches_pending_when_implicit_string_is_too_short():
    source = "data work.out; set work.in; if value > 0 then nivel='A'; else nivel='LARGO'; run;"
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_derive_maps_select_when_text_literals_and_keeps_value_lists_pending():
    simple = (
        "data work.out; set work.in; select; when (x > 2) y='alto'; "
        "when (x <= 2) y='bajo'; otherwise y='nulo'; end; run;"
    )
    compiled, _ = compile_project({"p.sas": simple})
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {"name": "y", "expression": "If([x] > 2, 'alto', If([x] <= 2, 'bajo', 'nulo'))"}
    ]
    serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))

    value_list = (
        "data work.out; set work.in; select(x); when (1, 2) y='a'; "
        "when (3) y='b'; otherwise y='c'; end; run;"
    )
    compiled, _ = compile_project({"p.sas": value_list})
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {
            "name": "y",
            "expression": "If(([x] = 1) or ([x] = 2), 'a', If([x] = 3, 'b', 'c'))",
        }
    ]
    serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))


def test_derive_maps_single_argument_text_functions_with_simple_fields():
    for sas_function, qlik_function in [
        ("UPCASE", "Upper"),
        ("LOWCASE", "Lower"),
        ("PROPCASE", "Capitalize"),
        ("STRIP", "Trim"),
        ("COMPRESS", "PurgeChar"),
    ]:
        source = f"data work.out; set work.in; result={sas_function}(text); run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        expression = (
            f"{qlik_function}([text], ' ')"
            if sas_function == "COMPRESS"
            else f"{qlik_function}([text])"
        )
        assert derived.params["fields"] == [{"name": "result", "expression": expression}]
        assert derived.status == "parcial"


def test_derive_keeps_propcase_with_custom_delimiters_or_expression_pending():
    for expression in ("PROPCASE(text, '-')", "PROPCASE(UPCASE(text))"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_propcase_simple_field_maps_to_capitalize_and_serializes():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=propcase(text); run;"}
    )

    graph = map_graph(compiled["p.sas"].plan.graph)
    derived = graph.nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [{"name": "result", "expression": "Capitalize([text])"}]
    assert derived.params["source_assignment"]["expression"] == "propcase(text)"
    assert derived.evidence
    assert "delimitadores" in " ".join(derived.notes).lower()
    serialize_local_dfw(graph)


def test_derive_maps_length_and_lengthn_with_sas_blank_semantics():
    for sas_function, expected in (
        (
            "LENGTH",
            "If(IsNull([text]) or Len(RTrim([text])) = 0, 1, Len(RTrim([text])))",
        ),
        ("LENGTHN", "If(IsNull([text]), 0, Len(RTrim([text])))"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={sas_function}(text); run;"}
        )
        graph = map_graph(compiled["p.sas"].plan.graph)
        derived = graph.nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert "blancos" in " ".join(derived.notes).lower()
        serialize_local_dfw(graph)

    supported, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=LENGTHC(text); run;"}
    )
    lengthc = map_graph(supported["p.sas"].plan.graph).nodes[1]
    assert lengthc.kind == "Calculate fields"
    assert lengthc.params["fields"][0]["expression"] == "Len([text])"
    assert lengthc.status == "parcial"


def test_derive_maps_trim_without_removing_leading_spaces():
    expression = "TRIM(text)"
    compiled, _ = compile_project(
        {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [{"name": "result", "expression": "RTrim([text])"}]
    assert derived.params["source_assignment"]["expression"] == expression
    assert derived.evidence
    assert "missing" in " ".join(derived.notes).lower()


def test_derive_keeps_trim_of_compound_argument_pending():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=trim(text || suffix); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_derive_maps_index_with_simple_field_and_nonempty_ascii_literal():
    for expression, expected in (
        ("INDEX(text, 'c')", "Index([text], 'c')"),
        ('index(text, "b")', "Index([text], 'b')"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence


def test_derive_keeps_index_outside_simple_ascii_literal_subset_pending():
    for expression in (
        "index(text, '')",
        "index(text, 'é')",
        "index(text, excerpt)",
        "index(text || suffix, 'x')",
        "index(text, 'x', 2)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_derive_maps_find_ascii_literal_with_case_modifier_or_positive_start():
    for expression, expected in (
        ("FIND(text, 'b', 'i')", "Index(Upper([text]), 'B')"),
        (
            "FIND(text, 'c', , 4)",
            "If(Index(Mid([text], 4), 'c') = 0, 0, Index(Mid([text], 4), 'c') + 3)",
        ),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression


def test_derive_keeps_find_forms_outside_positive_ascii_subset_pending():
    for expression in (
        "FIND(text, '')",
        "FIND(text, 'é')",
        "FIND(text, 'x', 't')",
        "FIND(text, 'x', -2)",
        "FIND(text, 'x', start_position)",
        "FIND(text || suffix, 'x')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_derive_maps_repeat_with_simple_field_and_nonnegative_integer_literal():
    for count, copies in ((0, 1), (2, 3)):
        expression = f"repeat(text, {count})"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "result", "expression": f"Repeat([text], {copies})"}
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert "missing" in " ".join(derived.notes).lower()


def test_derive_keeps_repeat_outside_simple_literal_subset_pending():
    for expression in (
        "repeat(text, -1)",
        "repeat(text, 2.5)",
        "repeat(text, count)",
        "repeat(text || suffix, 2)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_derive_maps_unary_numeric_functions_with_simple_fields():
    for sas_function, qlik_function in [
        ("ABS", "Fabs"),
        ("CEIL", "Ceil"),
        ("FLOOR", "Floor"),
        ("SQRT", "Sqrt"),
        ("LOG", "Log"),
        ("EXP", "Exp"),
        ("SIGN", "Sign"),
    ]:
        expression = f"{sas_function.lower()}(value)"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "result", "expression": f"{qlik_function}([value])"}
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert "missing/NULL" in " ".join(derived.notes)


def test_derive_keeps_non_unary_numeric_forms_outside_the_subset():
    for expression in ("sqrt(value + 1)", "abs(sqrt(value))"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_derive_text_function_with_options_or_nested_argument_stays_pending():
    for expression in (
        "COMPRESS(text, 'a', 't')",
        "COMPRESS(text, 'x', 'd')",
        "COMPRESS(text, '', 'ds')",
        "COMPRESS(text, 'é')",
        "UPCASE(STRIP(text), 'a')",
        "UPCASE(text, 'a')",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_compress_maps_case_insensitive_ascii_literal_and_rejects_other_forms():
    for expression, expected in (
        ("COMPRESS(text, 'a', 'i')", "PurgeChar([text], 'aA')"),
        ("compress(text, 'aB!', 'I')", "PurgeChar([text], 'aABb!')"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence

    for expression in (
        "COMPRESS(text, '', 'i')",
        "COMPRESS(text, 'é', 'i')",
        "COMPRESS(text, 'a', 'ki')",
        "COMPRESS(text || suffix, 'a', 'i')",
        "COMPRESS(text, 'a' || suffix, 'i')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_compress_maps_ascii_alphabet_classes_and_rejects_other_forms():
    for expression, expected in (
        (
            "COMPRESS(text, '', 'a')",
            "PurgeChar([text], 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')",
        ),
        ("COMPRESS(text, '', 'l')", "PurgeChar([text], 'abcdefghijklmnopqrstuvwxyz')"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence

    for expression in (
        "COMPRESS(text, 'x', 'a')",
        "COMPRESS(text, '', 'al')",
        "COMPRESS(text || suffix, '', 'l')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_compress_maps_space_modifier_to_explicit_sas_space_characters():
    expected = "PurgeChar([text], ' ' & Chr(9) & Chr(10) & Chr(11) & Chr(12) & Chr(13) & Chr(160))"
    for modifier in ("S", "s"):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result=COMPRESS(text, '', '{modifier}'); run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.evidence


def test_compress_space_modifier_keeps_combined_or_character_list_forms_pending():
    for expression in (
        "COMPRESS(text, '', 'DS')",
        "COMPRESS(text, 'x', 'S')",
        "COMPRESS(text || suffix, '', 'S')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_compress_space_modifier_corpus_case_serializes_to_local_dfw():
    path = (
        Path(__file__).resolve().parents[1]
        / "corpus"
        / "L4"
        / "l4_105_vec_compress_omitido_ss"
        / "programa.sas"
    )
    compiled, _ = compile_project({str(path): path.read_text(encoding="utf-8")})

    mapped = map_graph(compiled[str(path)].plan.graph)
    serialized = serialize_local_dfw(mapped)

    assert serialized["dataflow"]["graph"]["nodes"]
    assert any(
        node.params.get("fields")
        == [
            {
                "name": "RESULTADO",
                "expression": "PurgeChar([TEXTO], ' ' & Chr(9) & Chr(10) & Chr(11) & Chr(12) & Chr(13) & Chr(160))",
            }
        ]
        for node in mapped.nodes
    )


def test_compbl_maps_only_a_simple_field_and_preserves_pending_compounds():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=compbl(text); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {"name": "result", "expression": "ReplaceRegEx([text], ' {2,}', ' ')"}
    ]
    assert derived.evidence

    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=compbl(text || suffix); run;"}
    )
    pending = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert pending.kind == "Pending:derive"
    assert pending.evidence


def test_compbl_corpus_case_serializes_to_local_dfw():
    path = (
        Path(__file__).resolve().parents[1]
        / "corpus"
        / "L4"
        / "l4_138_vec_compbl_sin_literales"
        / "programa.sas"
    )
    compiled, _ = compile_project({str(path): path.read_text(encoding="utf-8")})
    mapped = map_graph(compiled[str(path)].plan.graph)

    serialized = serialize_local_dfw(mapped)

    assert serialized["dataflow"]["graph"]["nodes"]
    assert any(
        node.params.get("fields")
        == [
            {
                "name": "RESULTADO",
                "expression": "ReplaceRegEx([TEXTO], ' {2,}', ' ')",
            }
        ]
        for node in mapped.nodes
    )


def test_mod_maps_simple_numeric_fields_to_fmod_and_rejects_other_forms():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=mod(dividend, divisor); run;"}
    )
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {"name": "result", "expression": "Fmod([dividend], [divisor])"}
    ]
    assert derived.evidence
    assert any("precisión" in note.lower() for note in derived.notes)

    for expression in (
        "mod(dividend, 0)",
        "mod(dividend + offset, divisor)",
        "mod(dividend, divisor + offset)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )
        pending = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert pending.kind == "Pending:derive"
        assert pending.evidence


def test_mod_corpus_case_serializes_to_local_dfw():
    path = (
        Path(__file__).resolve().parents[1]
        / "corpus"
        / "L4"
        / "l4_153_vec_mod_sin_literales"
        / "programa.sas"
    )
    compiled, _ = compile_project({str(path): path.read_text(encoding="utf-8")})
    mapped = map_graph(compiled[str(path)].plan.graph)

    serialized = serialize_local_dfw(mapped)

    assert serialized["dataflow"]["graph"]["nodes"]
    assert any(
        node.params.get("fields")
        == [
            {
                "name": "RESULTADO",
                "expression": "Fmod([DIVIDENDO], [DIVISOR])",
            }
        ]
        for node in mapped.nodes
    )


def test_min_max_map_two_or_three_simple_fields_with_null_guards():
    for function, expected in (
        (
            "MIN",
            "If(IsNull([a]), If(IsNull([b]), Null(), [b]), If(IsNull([b]), [a], If([a] <= [b], [a], [b])))",
        ),
        (
            "MAX",
            "If(IsNull([a]), If(IsNull([b]), Null(), [b]), If(IsNull([b]), [a], If([a] >= [b], [a], [b])))",
        ),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={function}(a, b); run;"}
        )
        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.evidence
        assert "missing" in " ".join(derived.notes).lower()

    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=min(a, b, c); run;"}
    )
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    expression = derived.params["fields"][0]["expression"]
    assert all(f"[{name}]" in expression for name in ("a", "b", "c"))
    assert expression.count("IsNull(") >= 3
    assert "Null()" in expression


def test_min_max_keep_more_than_three_or_non_simple_arguments_pending():
    for expression in (
        "min(a, b, c, d)",
        "max(a + 1, b)",
        "min(a, 0)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )
        pending = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert pending.kind == "Pending:derive"
        assert pending.evidence


def test_min_max_corpus_cases_serialize_to_local_dfw():
    for case in (
        "l4_163_vec_min_sin_literales",
        "l4_164_vec_max_sin_literales",
    ):
        path = Path(__file__).resolve().parents[1] / "corpus" / "L4" / case / "programa.sas"
        compiled, _ = compile_project({str(path): path.read_text(encoding="utf-8")})
        mapped = map_graph(compiled[str(path)].plan.graph)

        serialized = serialize_local_dfw(mapped)

        assert serialized["dataflow"]["graph"]["nodes"]
        assert any(
            node.params.get("fields")
            and node.params["fields"][0]["expression"].startswith("If(IsNull(")
            for node in mapped.nodes
        )


def test_n_and_nmiss_map_simple_fields_to_explicit_null_counts():
    for function, expected in (
        (
            "N",
            "If(IsNull([a]), 0, 1) + If(IsNull([b]), 0, 1) + If(IsNull([c]), 0, 1)",
        ),
        (
            "NMISS",
            "If(IsNull([a]), 1, 0) + If(IsNull([b]), 1, 0) + If(IsNull([c]), 1, 0)",
        ),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={function}(a, b, c); run;"}
        )
        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.evidence
        assert "missing" in " ".join(derived.notes).lower()


def test_n_and_nmiss_keep_non_simple_or_more_than_three_arguments_pending():
    for expression in (
        "n(a, b, c, d)",
        "nmiss(a + 1, b)",
        "nmiss(a, 0)",
        "n(of a--c)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )
        pending = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert pending.kind == "Pending:derive"
        assert pending.evidence


def test_n_and_nmiss_corpus_cases_serialize_to_local_dfw():
    for case in (
        "l4_165_vec_n_sin_literales",
        "l4_166_vec_nmiss_sin_literales",
    ):
        path = Path(__file__).resolve().parents[1] / "corpus" / "L4" / case / "programa.sas"
        compiled, _ = compile_project({str(path): path.read_text(encoding="utf-8")})
        mapped = map_graph(compiled[str(path)].plan.graph)

        serialized = serialize_local_dfw(mapped)

        assert serialized["dataflow"]["graph"]["nodes"]
        assert any(
            node.params.get("fields") and "IsNull(" in node.params["fields"][0]["expression"]
            for node in mapped.nodes
        )


def test_compress_maps_literal_lists_keep_modifier_and_digit_class():
    for expression, expected in (
        ("COMPRESS(text, '12')", "PurgeChar([text], '12')"),
        ("COMPRESS(text, 'ABCD', 'k')", "KeepChar([text], 'ABCD')"),
        ("COMPRESS(text, '', 'd')", "PurgeChar([text], '0123456789')"),
        ("COMPRESS(text, '', 'D')", "PurgeChar([text], '0123456789')"),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"


def test_count_maps_ascii_substring_with_optional_case_insensitive_modifier():
    for expression, expected in (
        ("COUNT(text, 'an')", "SubStringCount([text], 'an')"),
        ('count(text, "a", "I")', "SubStringCount(Upper([text]), 'A')"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        notes = " ".join(derived.notes).lower()
        assert "missing/null" in notes
        assert "solap" in notes

    for expression in (
        "COUNT(text, '')",
        "COUNT(text, 'é')",
        "COUNT(text, 'a', 't')",
        "COUNT(text, 'a', 'it')",
        "COUNT(text || suffix, 'a')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_tranwrd_maps_nonempty_ascii_literals_to_replace():
    for expression, expected in (
        ("TRANWRD(text, 'abc', 'x')", "Replace([text], 'abc', 'x')"),
        ('tranwrd(text, "z", "y")', "Replace([text], 'z', 'y')"),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"


def test_tranwrd_zero_length_or_nonliteral_arguments_stay_pending():
    for expression in (
        "TRANWRD(text, '', 'x')",
        "TRANWRD(text, 'x', '')",
        "TRANWRD(text, needle, 'x')",
        "TRANWRD(text, 'x', replacement)",
        "TRANWRD(text, 'é', 'x')",
        "TRANWRD(STRIP(text), 'x', 'y')",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_scan_simple_field_with_explicit_delimiters_maps_to_subfield_regex():
    cases = (
        ("SCAN(text, 1, ',')", 1, ","),
        ("SCAN(text, 2, ',')", 2, ","),
        ("SCAN(text, 3, ',|')", 3, ",|"),
    )
    for expression, count, delimiters in cases:
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
        escaped = "," if delimiters == "," else ",\\|"
        pattern = f"[{escaped}]+"
        extraction = (
            f"SubFieldRegEx(ReplaceRegEx([text], '^{pattern}|{pattern}$', ''), "
            f"'{pattern}', {count})"
        )

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "result", "expression": f"If(IsNull({extraction}), ' ', {extraction})"}
        ]
        serialized = serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))
        assert any(
            node["component"]["properties"]["configuration"].get("calculateFields")
            for node in serialized["dataflow"]["graph"]["nodes"]
        )


def test_scan_modifiers_dynamic_arguments_and_compounds_stay_pending():
    for expression in (
        "SCAN(text, 2, ',|', 'M')",
        "SCAN(text, occurrence, ',')",
        "SCAN(TRIM(text), 2, ',')",
        "SCAN(text, 0, ',')",
        "SCAN(text, 2, '\\\\')",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.params["assignments"] == [{"target": "result", "expression": expression}]


@pytest.mark.parametrize(
    "case_id",
    (
        "l4_123_vec_scan_3_s2c",
        "l4_124_vec_scan_2_s2c",
        "l4_15_scan_delimitador_fuera_de_rango",
    ),
)
def test_scan_cases_in_local_corpus_serialize_to_dataflow(case_id):
    source_path = Path(__file__).parents[1] / "corpus" / "L4" / case_id / "programa.sas"
    compiled, _ = compile_project({"p.sas": source_path.read_text(encoding="utf-8")})

    document = serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))

    processors = document["dataflow"]["graph"]["nodes"]
    calculate_fields = [
        node["component"]["properties"]["configuration"].get("calculateFields")
        for node in processors
    ]
    expressions = [
        field["expressionStatement"] for fields in calculate_fields if fields for field in fields
    ]
    assert any("SubFieldRegEx" in expression for expression in expressions)


@pytest.mark.parametrize(
    ("expression", "expected"),
    (
        (
            "SUM(a, b)",
            "If(IsNull([a]) and IsNull([b]), Null(), RangeSum([a], [b]))",
        ),
        (
            "SUM(a, b, c)",
            "If(IsNull([a]) and IsNull([b]) and IsNull([c]), Null(), RangeSum([a], [b], [c]))",
        ),
        (
            "MEAN(a, b, c)",
            "If(IsNull([a]) and IsNull([b]) and IsNull([c]), Null(), RangeAvg([a], [b], [c]))",
        ),
        ("MEAN(a)", "If(IsNull([a]), Null(), RangeAvg([a]))"),
    ),
)
def test_row_sum_and_mean_map_to_qlik_range_functions(expression, expected):
    compiled, _ = compile_project(
        {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [{"name": "result", "expression": expected}]


def test_row_sum_and_mean_keep_non_field_or_empty_arguments_pending():
    for expression in (
        "SUM()",
        "SUM(1, 2)",
        "SUM(a + b, c)",
        "MEAN(of a-b)",
        "MEAN(a, 2)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


@pytest.mark.parametrize(
    "case_id",
    (
        "l4_159_vec_sum_sin_literales_a2_NN",
        "l4_160_vec_sum_sin_literales_a3_NNN",
        "l4_161_vec_mean_sin_literales_a3_NNN",
        "l4_162_vec_mean_sin_literales_a1_N",
    ),
)
def test_row_sum_and_mean_corpus_cases_serialize_to_dataflow(case_id):
    source_path = Path(__file__).parents[1] / "corpus" / "L4" / case_id / "programa.sas"
    compiled, _ = compile_project({"p.sas": source_path.read_text(encoding="utf-8")})

    document = serialize_local_dfw(map_graph(compiled["p.sas"].plan.graph))

    calculated = [
        node["component"]["properties"]["configuration"].get("calculateFields")
        for node in document["dataflow"]["graph"]["nodes"]
    ]
    expressions = [
        field["expressionStatement"] for fields in calculated if fields for field in fields
    ]
    assert any("RangeSum(" in expression or "RangeAvg(" in expression for expression in expressions)


def test_numeric_input_w_informat_maps_with_explicit_decimal_settings():
    for expression, expected in (
        (
            "INPUT(LEFT(text), 20.)",
            "Num#(Trim(Left(LTrim([text]), 20)), '#', '.', '')",
        ),
        (
            "INPUT(text, 8.0)",
            "Num#(Trim(Left([text], 8)), '#', '.', '')",
        ),
        (
            "INPUT(text, 8.00)",
            "Num#(Trim(Left([text], 8)), '#', '.', '')",
        ),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"
        assert "notación científica" in " ".join(derived.notes).lower()


def test_numeric_input_w_informat_maps_when_target_is_declared_double():
    source = """data work.out;
    format result 20.;
    set work.in;
    result=input(left(text), 20.);
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {"name": "result", "expression": "Num#(Trim(Left(LTrim([text]), 20)), '#', '.', '')"}
    ]
    assert derived.status == "parcial"


def test_numeric_input_w_informat_stays_pending_when_target_is_declared_string():
    source = """data work.out;
    length result $20.;
    set work.in;
    result=input(left(text), 20.);
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Pending:derive"


def test_numeric_input_keeps_unsupported_informats_pending():
    for expression in (
        "INPUT(text, 8.31)",
        "INPUT(text, YYMMDD8.)",
        "INPUT(LEFT(text), 33.)",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.params["assignments"] == [{"target": "result", "expression": expression}]


def test_datdif_actual_day_bases_map_to_date_serial_difference():
    for basis in ("ACT/ACT", "ACT/360", "ACT/365"):
        expression = f"DATDIF(FECHA_INICIO, FECHA_FIN, '{basis}')"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "result", "expression": "[FECHA_FIN] - [FECHA_INICIO]"}
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert any("missing/null" in note.lower() for note in derived.notes)

    for expression in (
        "DATDIF(FECHA_INICIO, FECHA_FIN, BASIS)",
        "DATDIF(FECHA_INICIO + 1, FECHA_FIN, 'ACT/ACT')",
        "DATDIF(FECHA_INICIO, FECHA_FIN, 'ACT/ACT\")",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_yrdif_actual_fixed_year_bases_map_to_day_difference_fraction():
    for basis, denominator in (("ACT/360", 360), ("ACT/365", 365)):
        expression = f"YRDIF(start_date, end_date, '{basis}')"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {
                "name": "result",
                "expression": f"([end_date] - [start_date]) / {denominator}",
            }
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert any("missing/null" in note.lower() for note in derived.notes)

    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=YRDIF(start_date,end_date,'AGE'); run;"}
    )
    age = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert age.kind == "Calculate fields"
    assert "366" in age.params["fields"][0]["expression"]

    for expression in (
        "YRDIF(start_date, end_date)",
        "YRDIF(start_date, end_date, basis)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_yrdif_act_act_maps_common_and_leap_year_day_portions():
    expression = "YRDIF(start_date, end_date, 'ACT/ACT')"
    compiled, _ = compile_project(
        {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    qlik_expression = derived.params["fields"][0]["expression"]
    assert qlik_expression.startswith("If([end_date] < [start_date], -")
    assert "MakeDate(" in qlik_expression
    assert "Floor(" in qlik_expression
    assert "366" in qlik_expression
    assert "/ 365" in qlik_expression
    assert "365 * 366" in qlik_expression
    assert derived.params["source_assignment"]["expression"] == expression
    assert derived.evidence
    assert any("missing/null" in note.lower() for note in derived.notes)

    for expression in (
        "YRDIF(start_date, end_date)",
        "YRDIF(start_date, end_date, basis)",
        "YRDIF(start_date + 1, end_date, 'ACT/ACT')",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )
        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_30_360_date_differences_keep_sas_month_end_adjustments():
    for function, expected_suffix in (
        ("DATDIF", ""),
        ("YRDIF", " / 360"),
    ):
        expression = f"{function}(start_date, end_date, '30/360')"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        qlik_expression = derived.params["fields"][0]["expression"]
        assert qlik_expression.startswith("If([end_date] < [start_date], -")
        assert "MonthEnd(" in qlik_expression
        assert "Day(" in qlik_expression
        assert ") * 360" in qlik_expression
        if expected_suffix:
            assert qlik_expression.endswith(expected_suffix)
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert any("missing/null" in note.lower() for note in derived.notes)

    for expression in (
        "DATDIF(start_date, end_date, BASIS)",
        "DATDIF(start_date + 1, end_date, '30/360')",
        "YRDIF(start_date, end_date)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_intck_discrete_calendar_boundaries_map_to_qlik_date_expressions():
    offset = 21916
    cases = (
        (
            "INTCK('day', start_date, end_date)",
            "[end_date] - [start_date]",
        ),
        (
            "INTCK('week', start_date, end_date)",
            f"(WeekStart([end_date] + {offset}, 0, 6) "
            f"- WeekStart([start_date] + {offset}, 0, 6)) / 7",
        ),
        (
            "INTCK('month', start_date, end_date)",
            f"12 * (Year([end_date] + {offset}) - Year([start_date] + {offset})) "
            f"+ Month([end_date] + {offset}) - Month([start_date] + {offset})",
        ),
        (
            "INTCK('year', start_date, end_date)",
            f"Year([end_date] + {offset}) - Year([start_date] + {offset})",
        ),
    )
    for expression, expected in cases:
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        assert any("missing/null" in note.lower() for note in derived.notes)

    for expression in (
        "INTCK('month', start_date, end_date, 'c')",
        "INTCK('qtr', start_date, end_date)",
        "INTCK('week.2', start_date, end_date)",
        "INTCK('day', start_date + 1, end_date)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.evidence


def test_intnx_calendar_intervals_map_with_explicit_serial_and_week_settings():
    for expression, expected in (
        (
            "INTNX('day', FECHA_SAS, INCREMENTO)",
            "[FECHA_SAS] + [INCREMENTO]",
        ),
        (
            "INTNX('week', FECHA_SAS, INCREMENTO)",
            "WeekStart([FECHA_SAS] + 21916, [INCREMENTO], 6) - 21916",
        ),
        (
            "INTNX('week', FECHA_SAS, INCREMENTO, 'same')",
            "[FECHA_SAS] + 7 * [INCREMENTO]",
        ),
        (
            "INTNX('week', FECHA_SAS, INCREMENTO, 'end')",
            "Floor(WeekEnd([FECHA_SAS] + 21916, [INCREMENTO], 6)) - 21916",
        ),
        (
            "INTNX('month', FECHA_SAS, INCREMENTO)",
            "MonthStart([FECHA_SAS] + 21916, [INCREMENTO]) - 21916",
        ),
        (
            "INTNX('month', FECHA_SAS, INCREMENTO, 'same')",
            "AddMonths([FECHA_SAS] + 21916, [INCREMENTO]) - 21916",
        ),
        (
            "INTNX('month', FECHA_SAS, INCREMENTO, 'end')",
            "Floor(MonthEnd([FECHA_SAS] + 21916, [INCREMENTO])) - 21916",
        ),
        (
            "INTNX('qtr', FECHA_SAS, INCREMENTO)",
            "QuarterStart([FECHA_SAS] + 21916, [INCREMENTO], 1) - 21916",
        ),
        (
            "INTNX('qtr', FECHA_SAS, INCREMENTO, 'same')",
            "AddMonths([FECHA_SAS] + 21916, 3 * [INCREMENTO]) - 21916",
        ),
        (
            "INTNX('qtr', FECHA_SAS, INCREMENTO, 'end')",
            "Floor(QuarterEnd([FECHA_SAS] + 21916, [INCREMENTO], 1)) - 21916",
        ),
        (
            "INTNX('year', FECHA_SAS, INCREMENTO)",
            "YearStart([FECHA_SAS] + 21916, [INCREMENTO], 1) - 21916",
        ),
        (
            "INTNX('year', FECHA_SAS, INCREMENTO, 'same')",
            "AddMonths([FECHA_SAS] + 21916, 12 * [INCREMENTO]) - 21916",
        ),
        (
            "INTNX('year', FECHA_SAS, INCREMENTO, 'end')",
            "Floor(YearEnd([FECHA_SAS] + 21916, [INCREMENTO], 1)) - 21916",
        ),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"
        assert "serial" in " ".join(derived.notes).lower()


def test_derive_maps_mdy_with_simple_fields_and_four_digit_year():
    for year in (1959, 1960, 2000, 2023, 2024):
        expression = f"MDY(MES, DIA, {year})"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [
            {"name": "result", "expression": f"MakeDate({year}, [MES], [DIA]) - 21916"}
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        notes = " ".join(derived.notes).lower()
        assert "missing/null" in notes
        assert "inválid" in notes


def test_mdy_outside_four_digit_simple_subset_stays_pending():
    for expression in (
        "MDY(month, day, year)",
        "MDY(month, day, 24)",
        "MDY(month, day, 999)",
        "MDY(month, day, 10000)",
        "MDY(month + 1, day, 2024)",
        "MDY(month, day - 1, 2024)",
        "MDY(month, day, 2024 + 1)",
        "MDY(month, day, SQRT(year))",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_derive_maps_date_components_from_simple_sas_serial_field():
    for function, expected in (
        ("YEAR", "Year([FECHA_SAS] + 21916)"),
        ("MONTH", "Month([FECHA_SAS] + 21916)"),
        ("DAY", "Day([FECHA_SAS] + 21916)"),
        ("QTR", "Ceil(Month([FECHA_SAS] + 21916) / 3)"),
    ):
        expression = f"{function.lower()}(FECHA_SAS)"
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.evidence
        notes = " ".join(derived.notes).lower()
        assert "missing/null" in notes
        assert "fecha sas" in notes
        if function == "MONTH":
            assert "dual" in notes


def test_unverified_date_component_forms_stay_pending():
    for expression in (
        "YEAR(FECHA_SAS + 1)",
        "MONTH(YEAR(FECHA_SAS))",
        "QTR(FECHA_SAS * 86400)",
        "WEEKDAY(FECHA_SAS + 1)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_weekday_maps_sas_serial_with_explicit_sunday_start():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=WEEKDAY(FECHA_SAS); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [
        {"name": "result", "expression": "WeekDay([FECHA_SAS] + 21916, 6) + 1"}
    ]
    assert derived.status == "parcial"
    assert "seriales de fecha SAS" in " ".join(derived.notes)


def test_intnx_unsupported_alignments_intervals_and_arguments_stay_pending():
    for expression in (
        "INTNX('month', date, steps, 'middle')",
        "INTNX('week2', date, steps)",
        "INTNX(interval, date, steps)",
        "INTNX('month', date + 1, steps)",
        "INTNX('month', date, steps + 1)",
        "INTNX('dtmonth', timestamp, steps)",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_round_common_units_map_with_sas_half_away_from_zero():
    for expression, expected in (
        ("ROUND(VALOR)", "Sign([VALOR]) * Round(Fabs([VALOR]))"),
        ("ROUND(VALOR, 1)", "Sign([VALOR]) * Round(Fabs([VALOR]), 1)"),
        ("ROUND(VALOR, 100)", "Sign([VALOR]) * Round(Fabs([VALOR]), 100)"),
        ("ROUND(VALOR, 0.1)", "Sign([VALOR]) * Round(Fabs([VALOR]), 0.1)"),
        ("ROUND(VALOR, 0.01)", "Sign([VALOR]) * Round(Fabs([VALOR]), 0.01)"),
        ("ROUND(VALOR, 0.11111)", "Sign([VALOR]) * Round(Fabs([VALOR]), 0.11111)"),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"
        assert "precisión" in " ".join(derived.notes).lower()


def test_round_unverified_units_and_expressions_stay_pending():
    for expression in (
        "ROUND(VALOR, 0)",
        "ROUND(VALOR, 0.000)",
        "ROUND(VALOR, -1)",
        "ROUND(VALOR, 1e-1)",
        "ROUND(VALOR, UNIT)",
        "ROUND(VALOR / 100, 0.01)",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_substr_with_explicit_positive_position_and_length_maps_to_mid():
    for expression, expected in (
        ("SUBSTR(CODIGO, 2, 3)", "Mid([CODIGO], 2, 3)"),
        ("substr(VALOR, 4, 2)", "Mid([VALOR], 4, 2)"),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.status == "parcial"
        assert "NULL" in " ".join(derived.notes)


def test_substr_without_proven_character_semantics_stays_pending():
    for expression in (
        "SUBSTR(CODIGO, 0, 2)",
        "SUBSTR(CODIGO, -1, 2)",
        "SUBSTR(CODIGO, 2, 0)",
        "SUBSTR(CODIGO, 2, -1)",
        "SUBSTR(CODIGO, POSICION, 2)",
        "SUBSTR(CODIGO, 2, LONGITUD)",
        "SUBSTR(CODIGO || SUFIJO, 2, 3)",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_substr_with_positive_position_and_omitted_length_maps_to_mid():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=SUBSTR(CODIGO, 4); run;"}
    )

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.params["fields"] == [{"name": "result", "expression": "Mid([CODIGO], 4)"}]
    assert derived.status == "parcial"
    assert "SBCS" in " ".join(derived.notes)


def test_substrn_with_positive_simple_arguments_maps_to_mid():
    for expression, expected in (
        ("SUBSTRN(VALOR, 2, 6)", "Mid([VALOR], 2, 6)"),
        ("substrn(CODIGO, 4, 2)", "Mid([CODIGO], 4, 2)"),
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.status == "parcial"
        assert "BEST32" in " ".join(derived.notes)
        assert "multibyte" in " ".join(derived.notes).lower()


def test_substrn_with_missing_or_nonpositive_arguments_stays_pending():
    for expression in (
        "SUBSTRN(CODIGO, 2)",
        "SUBSTRN(CODIGO, 0, 2)",
        "SUBSTRN(CODIGO, -1, 2)",
        "SUBSTRN(CODIGO, 2, 0)",
        "SUBSTRN(CODIGO, 2, -1)",
        "SUBSTRN(CODIGO, POSICION, 2)",
        "SUBSTRN(CODIGO, 2, LONGITUD)",
        "SUBSTRN(CODIGO || SUFIJO, 2, 3)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_put_z2_on_simple_numeric_field_maps_to_num_with_fixed_zeroes():
    for expression, field in (("PUT(MES, Z2.)", "MES"), ("put(DIA,z2.)", "DIA")):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.params["fields"] == [
            {"name": "result", "expression": f"Num([{field}], '00')"}
        ]
        assert derived.params["source_assignment"]["expression"] == expression
        assert derived.status == "parcial"
        notes = " ".join(derived.notes).lower()
        assert "dual" in notes
        assert "overflow" in notes


def test_put_other_formats_and_compound_values_stay_pending():
    for expression in (
        "PUT(MES, Z3.)",
        "PUT(MES, Z2.0)",
        "PUT(MES, Z2.1)",
        "PUT(MES + 1, Z2.)",
        "PUT(ESTADO, $Z2.)",
        "PUT(FECHA, DATE7.)",
    ):
        compiled, _ = compile_project(
            {"p.sas": f"data work.out; set work.in; result={expression}; run;"}
        )

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"


def test_derive_division_by_positive_integer_literal_maps_to_qlik():
    for expression, expected in (
        ("value / 2", "[value] / 2"),
        ("8 / 2", "8 / 2"),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression


def test_derive_division_by_zero_or_variable_and_other_unverified_arithmetic_stay_pending():
    for expression in (
        "value / 0",
        "value / divisor",
        "value / 2.5",
        "value + 1.5",
        "value ** 2",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.status == "pendiente"
        assert derived.params["assignments"] == [{"target": "result", "expression": expression}]
        assert "conversor" in " ".join(derived.notes).lower()


def test_parenthesized_integer_arithmetic_maps_with_shared_renderer():
    compiled, _ = compile_project(
        {"p.sas": "data work.out; set work.in; result=(value + 1) * 2; run;"}
    )
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert derived.kind == "Calculate fields"
    assert derived.params["fields"][0]["expression"] == "(([value] + 1) * 2)"


def test_trim_concatenation_preserves_literal_spaces():
    source = "data work.out; set work.in; result=trim(first)||' ('||trim(city)||')'; run;"
    compiled, _ = compile_project({"p.sas": source})
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert derived.params["fields"][0]["expression"] == (
        "RTrim([first]) & ' (' & RTrim([city]) & ')'"
    )


def test_declared_length_limits_concatenation():
    source = "data work.out; set work.in; length result $ 6; result=trim(first)||'-OK'; run;"
    compiled, _ = compile_project({"p.sas": source})
    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]
    assert derived.params["fields"][0]["expression"] == "Left(RTrim([first]) & '-OK', 6)"


def test_derive_coalescec_of_two_or_three_simple_fields_maps_in_order():
    for expression, expected in (
        (
            "COALESCEC(text_1, text_2)",
            "If(IsNull([text_1]) or Len(Trim([text_1])) = 0, "
            "If(IsNull([text_2]) or Len(Trim([text_2])) = 0, '', [text_2]), [text_1])",
        ),
        (
            "coalescec(text_1, text_2, text_3)",
            "If(IsNull([text_1]) or Len(Trim([text_1])) = 0, "
            "If(IsNull([text_2]) or Len(Trim([text_2])) = 0, "
            "If(IsNull([text_3]) or Len(Trim([text_3])) = 0, '', [text_3]), [text_2]), "
            "[text_1])",
        ),
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Calculate fields"
        assert derived.status == "parcial"
        assert derived.params["fields"] == [{"name": "result", "expression": expected}]
        assert derived.params["source_assignment"]["expression"] == expression


def test_derive_coalescec_simple_field_with_nonempty_ascii_fallback_maps():
    expression = "COALESCEC(CIUDAD, 'SIN CIUDAD')"
    source = f"data work.out; set work.in; ciudad_ok={expression}; run;"
    compiled, _ = compile_project({"p.sas": source})

    derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

    assert derived.kind == "Calculate fields"
    assert derived.status == "parcial"
    assert derived.params["fields"] == [
        {
            "name": "ciudad_ok",
            "expression": "If(IsNull([CIUDAD]) or Len(Trim([CIUDAD])) = 0, 'SIN CIUDAD', [CIUDAD])",
        }
    ]
    assert derived.params["source_assignment"]["expression"] == expression


def test_derive_coalescec_outside_two_or_three_simple_fields_stays_pending():
    for expression in (
        "COALESCEC(text_1)",
        "COALESCEC(text_1, text_2, text_3, text_4)",
        "COALESCEC(text_1, STRIP(text_2))",
        "COALESCEC(text_1, '')",
        "COALESCEC(text_1, 'literal''with quote')",
    ):
        source = f"data work.out; set work.in; result={expression}; run;"
        compiled, _ = compile_project({"p.sas": source})

        derived = map_graph(compiled["p.sas"].plan.graph).nodes[1]

        assert derived.kind == "Pending:derive"
        assert derived.params["assignments"] == [{"target": "result", "expression": expression}]


def test_derive_inside_fused_map_keeps_following_steps_in_order():
    source = "data work.out; set work.in; copied=value; rename copied=alias; keep alias; run;"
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


def test_drop_without_input_schema_maps_to_partial_remove_fields():
    graph = Graph()
    graph.add_operator(Operator("drop", "select", {"mode": "drop", "names": ["secret"]}))

    result = map_graph(graph)

    assert result.nodes[0].kind == "Remove fields"
    assert result.nodes[0].status == "parcial"
    assert result.nodes[0].params["names"] == ["secret"]
    assert "esquema" in " ".join(result.nodes[0].notes).lower()


def test_drop_with_complete_input_schema_emits_remaining_fields_in_schema_order():
    graph = Graph()
    graph.add_operator(
        Operator(
            "source",
            "read",
            {"dataset": "WORK.input"},
            schema=[
                Column("id", "Integer", source="catalog"),
                Column("secret", "String", source="catalog"),
                Column("label", "String", source="catalog"),
            ],
        )
    )
    graph.add_operator(Operator("drop", "select", {"mode": "drop", "names": ["secret"]}))
    graph.add_edge(Edge("source", "drop", "WORK.input"))

    result = map_graph(graph)

    assert result.nodes[1].kind == "Select fields"
    assert result.nodes[1].status == "parcial"
    assert result.nodes[1].params["mode"] == "keep"
    assert result.nodes[1].params["names"] == ["id", "label"]


def test_rename_with_complete_input_schema_preserves_unrenamed_fields():
    graph = Graph()
    graph.add_operator(
        Operator(
            "source",
            "read",
            {"dataset": "WORK.input"},
            schema=[
                Column("id", "Integer", source="catalog"),
                Column("old_name", "String", source="catalog"),
                Column("label", "String", source="catalog"),
            ],
        )
    )
    graph.add_operator(Operator("rename", "rename", {"pairs": [["old_name", "new_name"]]}))
    graph.add_edge(Edge("source", "rename", "WORK.input"))

    result = map_graph(graph)

    assert result.nodes[1].kind == "Select fields"
    assert result.nodes[1].status == "parcial"
    assert result.nodes[1].params["mode"] == "keep"
    assert result.nodes[1].params["names"] == ["id", "old_name", "label"]
    assert result.nodes[1].params["pairs"] == [["old_name", "new_name"]]


def test_map_steps_propagate_schema_through_rename_then_drop():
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
            {
                "steps": [
                    {"kind": "rename", "params": {"pairs": [["old_name", "new_name"]]}},
                    {"kind": "select", "params": {"mode": "drop", "names": ["id"]}},
                ]
            },
        )
    )
    graph.add_edge(Edge("source", "mapped", "WORK.input"))

    result = map_graph(graph)

    assert [node.params["names"] for node in result.nodes[1:]] == [
        ["id", "old_name", "label"],
        ["new_name", "label"],
    ]
    assert result.nodes[1].params["pairs"] == [["old_name", "new_name"]]
    assert result.nodes[2].status == "parcial"


def test_drop_unknown_field_and_rename_collision_stay_pending():
    for kind, params, columns in (
        ("select", {"mode": "drop", "names": ["missing"]}, [Column("id")]),
        ("rename", {"pairs": [["old", "id"]]}, [Column("id"), Column("old")]),
    ):
        graph = Graph()
        graph.add_operator(Operator("source", "read", {}, schema=columns))
        graph.add_operator(Operator("op", kind, params))
        graph.add_edge(Edge("source", "op", "WORK.input"))

        mapped = map_graph(graph).nodes[1]

        assert mapped.status == "pendiente"
        assert (
            "esquema" in " ".join(mapped.notes).lower() or "colis" in " ".join(mapped.notes).lower()
        )


def test_file_reads_and_writes_are_pending_source_and_target_nodes():
    graph = Graph()
    graph.add_operator(
        Operator("input", "read_file", {"datafile": "'/private/input.csv'", "dbms": "csv"})
    )
    graph.add_operator(
        Operator("output", "write_file", {"outfile": "'/private/output.csv'", "dbms": "csv"})
    )
    graph.add_edge(Edge("input", "output", "WORK.input"))

    result = map_graph(graph)

    assert [(node.kind, node.status) for node in result.nodes] == [
        ("Source", "pendiente"),
        ("Target", "pendiente"),
    ]
    assert result.nodes[0].params["datafile"] == "'/private/input.csv'"
    assert result.nodes[1].params["outfile"] == "'/private/output.csv'"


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
    assert "puertos de salida" in " ".join(mapped.notes).lower()
    assert [(edge.src, edge.dst, edge.dataset) for edge in result.edges] == [
        ("source", "branched", "(interno)")
    ]


def test_branched_map_with_explicit_outputs_maps_to_fork_and_filters():
    source = """data work.low work.copy work.high;
      set work.input;
      if amount <= 2 then output work.low work.copy;
      else if amount >= 4 then output work.high;
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    assert [node.kind for node in result.nodes] == [
        "Source",
        "Fork",
        "Filter",
        "Filter",
        "Filter",
        "Target",
        "Target",
        "Target",
    ]
    assert result.nodes[1].params["output_ports"] == [
        "DEFAULT",
        "OPTIONAL_1",
        "OPTIONAL_2",
    ]
    assert [node.params["source_expression"] for node in result.nodes if node.kind == "Filter"] == [
        "(amount <= 2)",
        "(amount <= 2)",
        "not (amount <= 2) and (amount >= 4)",
    ]
    fork_id = result.nodes[1].id
    assert [edge.src_port for edge in result.edges if edge.src == fork_id] == [
        "DEFAULT",
        "OPTIONAL_1",
        "OPTIONAL_2",
    ]
    document = serialize_local_dfw(result)
    nodes = document["dataflow"]["graph"]["nodes"]
    fork = next(node for node in nodes if node["component"]["type"] == "fork")
    assert fork["component"]["properties"]["configuration"] == {}
    assert [port["type"] for port in fork["handles"]["outgoing"][:3]] == [
        "DEFAULT",
        "OPTIONAL_1",
        "OPTIONAL_2",
    ]
    fork_handles = {item["type"]: item["id"] for item in fork["handles"]["outgoing"]}
    connections = document["dataflow"]["graph"]["edges"]
    assert {
        connection["sourceHandle"]
        for connection in connections
        if connection["sourceHandle"] in fork_handles.values()
    } >= {fork_handles["DEFAULT"], fork_handles["OPTIONAL_1"], fork_handles["OPTIONAL_2"]}
    filters = {node["label"]: node for node in nodes if node["component"]["type"] == "filter"}
    combined = filters[f"LOCAL_ONLY_{result.nodes[4].id}"]["component"]["properties"][
        "configuration"
    ]
    assert combined["logicalOpType"] == "ALL"
    assert [(item["operator"], item["value"]) for item in combined["filters"]] == [
        ("GREATER", "2"),
        ("GREATER_OR_EQUAL", "4"),
    ]


def test_branched_map_maps_homogeneous_or_and_keeps_mixed_logic_pending():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "map",
            "map",
            {
                "steps": [],
                "outputs": ["WORK.out"],
                "branches": [
                    {
                        "expression": "(left = 1) or (right = 2)",
                        "outputs": ["WORK.out"],
                    }
                ],
            },
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.out"}))
    graph.add_edge(Edge("source", "map", "WORK.input"))
    graph.add_edge(Edge("map", "target", "WORK.out"))

    result = map_graph(graph)

    predicate = next(node for node in result.nodes if node.kind == "Filter")
    assert predicate.params["filter_config"]["logicalOpType"] == "ANY"
    assert [item["operator"] for item in predicate.params["filter_config"]["filters"]] == [
        "EQUAL",
        "EQUAL",
    ]
    serialize_local_dfw(result)

    graph.operator("map").params["branches"][0]["expression"] = (
        "left = 1 and (right = 2 or other = 3)"
    )
    unsupported = map_graph(graph)
    assert next(node for node in unsupported.nodes if node.id == "map").kind == "Pending:map"


def test_branched_map_reduces_else_if_boolean_absorption_to_or_filter():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "mapped",
            "map",
            {
                "steps": [],
                "outputs": ["WORK.out"],
                "branches": [
                    {
                        "expression": "((left = 1)) or (not (left = 1) and (right = 2))",
                        "outputs": ["WORK.out"],
                    }
                ],
            },
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.out"}))
    graph.add_edge(Edge("source", "mapped", "WORK.input"))
    graph.add_edge(Edge("mapped", "target", "WORK.out"))

    result = map_graph(graph)

    assert not any(node.kind == "Pending:map" for node in result.nodes)
    predicate = next(node for node in result.nodes if node.kind == "Filter")
    assert predicate.params["filter_config"]["logicalOpType"] == "ANY"
    assert [item["columnName"] for item in predicate.params["filter_config"]["filters"]] == [
        "left",
        "right",
    ]


def test_boolean_reduction_preserves_case_sensitive_string_literals():
    assert (
        simplify_to_flat_filter("status = 'X' or (not (status = 'X') and code = 1)")
        == "(code = 1) or (status = 'X')"
    )


def test_branched_map_supports_mixed_conditional_and_unconditional_routes():
    source = """data work.first work.common work.other;
      set work.input;
      if value = 1 then output work.first work.common;
      else output work.common work.other;
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    assert not any(node.kind == "Pending:map" for node in result.nodes)
    fork = next(node for node in result.nodes if node.kind == "Fork")
    common_edge = next(edge for edge in result.edges if edge.dataset.casefold() == "work.common")
    assert common_edge.src == fork.id
    assert common_edge.src_port == "OPTIONAL_1"

    serialize_local_dfw(result)


def test_branched_map_merges_repeated_output_with_union_all():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "map",
            "map",
            {
                "steps": [],
                "outputs": ["WORK.common"],
                "branches": [
                    {"expression": "value = 1", "outputs": ["WORK.common"]},
                    {"expression": "value = 2", "outputs": ["WORK.common"]},
                ],
            },
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.common"}))
    graph.add_edge(Edge("source", "map", "WORK.input"))
    graph.add_edge(Edge("map", "target", "WORK.common"))

    result = map_graph(graph)

    shared = next(node for node in result.nodes if node.kind == "Union")
    assert shared.params["union_all"] is True
    assert len(shared.params["input_order"]) == 2
    assert not any(node.kind == "Pending:map" for node in result.nodes)

    document = serialize_local_dfw(result)
    union = next(
        node
        for node in document["dataflow"]["graph"]["nodes"]
        if node["component"]["type"] == "union"
    )
    assert union["component"]["properties"]["configuration"]["unionAll"] is True
    incoming = [
        edge
        for edge in document["dataflow"]["graph"]["edges"]
        if edge["targetHandle"] in {item["id"] for item in union["handles"]["incoming"]}
    ]
    assert len(incoming) == 2


def test_branched_map_preserves_continue_to_later_output():
    source = """data work.early work.late;
      set work.input;
      if value <= 2 then output work.early;
      if value >= 4 then output work.late;
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    assert not any(node.kind.startswith("Pending:") for node in result.nodes)
    node_kinds = {node.id: node.kind for node in result.nodes}
    filters = [node for node in result.nodes if node.kind == "Filter"]
    assert len(filters) == 2
    continue_edge = next(edge for edge in result.edges if edge.dst == filters[1].id)
    assert node_kinds[continue_edge.src] == "Fork"
    assert continue_edge.src_port == "OPTIONAL_1"
    assert [
        edge.dataset.casefold() for edge in result.edges if node_kinds[edge.dst] == "Target"
    ] == ["work.early", "work.late"]

    serialize_local_dfw(result)


def test_continue_without_path_to_later_write_remains_pending():
    graph = Graph()
    graph.add_operator(Operator("source", "read", {"dataset": "WORK.input"}))
    graph.add_operator(
        Operator(
            "map",
            "map",
            {
                "steps": [],
                "outputs": ["WORK.early"],
                "branches": [
                    {"expression": "value = 1", "outputs": ["WORK.early"]},
                    {"outputs": [], "continue": True},
                ],
            },
        )
    )
    graph.add_operator(Operator("target", "write", {"dataset": "WORK.early"}))
    graph.add_edge(Edge("source", "map", "WORK.input"))
    graph.add_edge(Edge("map", "target", "WORK.early"))

    result = map_graph(graph)

    assert next(node for node in result.nodes if node.id == "map").kind == "Pending:map"


def test_dead_simple_continuation_does_not_block_explicit_outputs():
    source = """data work.a work.b;
      set work.input;
      if value >= 4 then output work.a;
      output work.b;
      count = 1;
    run;"""
    compiled, _ = compile_project({"p.sas": source})
    result = map_graph(compiled["p.sas"].plan.graph)
    assert not any(node.kind == "Pending:map" for node in result.nodes)
    assert any(node.kind == "Fork" for node in result.nodes)


def test_sql_projection_after_filter_and_join_serializes():
    source = """proc import datafile='a.csv' out=work.a dbms=csv replace; run;
    proc import datafile='b.csv' out=work.b dbms=csv replace; run;
    proc sql; create table work.c as select a.id, b.nombre
    from work.a a inner join work.b b on a.id=b.id; quit;"""
    compiled, _ = compile_project({"p.sas": source})
    result = map_graph(compiled["p.sas"].plan.graph)
    assert any(node.kind == "Select fields" for node in result.nodes)
    serialize_local_dfw(result)


def test_single_target_output_maps_condition_to_filter():
    source = """data work.out;
      set work.input;
      if value >= 4 then output work.out;
    run;"""
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    assert [node.kind for node in result.nodes] == ["Source", "Filter", "Target"]
    predicate = result.nodes[1]
    assert predicate.params["filter_config"]["filters"][0]["operator"] == "GREATER_OR_EQUAL"
    serialize_local_dfw(result)
