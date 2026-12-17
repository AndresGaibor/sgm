from sgm.compile import compile_project
from sgm.qlik.dataflow.conditionals import dataflow_filter_configuration
from sgm.qlik.dataflow.dates import qlik_date_expression
from sgm.qlik.dataflow.group_last import last_group_node, running_group_node
from sgm.qlik.dataflow.project import translate_program
from sgm.qlik.dataflow.traduccion import map_graph


def test_dates_have_explicit_serial_offset_and_reject_invalid_constants():
    assert qlik_date_expression("input(fecha, yymmdd10.)")[0].startswith("Date#(")
    assert "21916" in qlik_date_expression("put(fecha, date9.)")[0]
    assert qlik_date_expression("mdy(2, 29, 2024)")[0] == "MakeDate(2024, 2, 29) - 21916"
    assert qlik_date_expression("mdy(2, 29, 2023)") is None


def test_static_filter_arithmetic_keeps_dynamic_values_pending():
    config = dataflow_filter_configuration("id <= 2 * 3")
    assert config["filters"][0]["value"] == "6"
    assert dataflow_filter_configuration("id <= variable * 3") is None


def test_declared_user_format_is_scoped_to_program():
    source = """proc format;
      value $estado 'A'='Activo' other='Otro';
    run;
    data work.out; set work.src; etiqueta=put(codigo,$estado.); run;"""
    compiled, _ = compile_project({"p.sas": source})
    plan = compiled["p.sas"].plan
    nodes = map_graph(plan.graph, plan.formatos).nodes
    calculation = next(n for n in nodes if n.kind == "Calculate fields")
    assert "Activo" in calculation.params["fields"][0]["expression"]
    assert any(n.kind == "Pending:derive" for n in map_graph(plan.graph).nodes)


def test_static_template_is_expanded_before_translation():
    source = """data work.src; input id; run;
    %macro partes;
    %do i=1 %to 2;
    proc sql; create table work.parte_&i. as
    select id from work.src where id <= &i.*3; quit;
    %end; %mend; %partes;"""
    result = translate_program("p", source, [(1, "p")], "sas")
    assert result.error is None
    assert "Pending:iterate" not in result.pending_kinds


def test_last_group_requires_exact_single_key_filter():
    params = {"reason": "by_group", "by": ["region"],
              "programa": [{"op": "filtra", "cond": "LAST.REGION"}]}
    node = last_group_node("n", params, [], ["source"])
    assert node.kind == "Script"
    assert "Order By [SGM_ROW_INDEX] Desc" in node.params["script"]
    assert last_group_node("n", {**params, "by": ["region", "year"]}, [], ["source"]) is None
    assert last_group_node("n", {**params, "programa": [{"op": "filtra", "cond": "FIRST.REGION"}]},
                           [], ["source"]) is None


def test_running_group_requires_reset_and_single_numeric_contribution():
    params = {"reason": "by_group", "by": ["region"], "programa": [
        {"op": "si", "cond": "FIRST.REGION", "target": "total", "expr": "0"},
        {"op": "suma", "target": "total", "expr": "amount"},
    ]}
    node = running_group_node("n", params, [], ["source"])
    assert "RangeSum(Peek('total'), Alt([amount], 0))" in node.params["script"]
    assert running_group_node("n", {**params, "by": []}, [], ["source"]) is None
