from sgm.compile import compile_project
from sgm.ir.models import Column
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.traduccion import map_graph


def test_sql_sum_and_average_map_only_with_typed_group_and_measure_fields():
    source = (
        "proc sql; create table work.out as "
        "select cliente_id, sum(saldo) as total, avg(saldo) as promedio, "
        "mean(saldo) as media "
        "from ejemplo_lz.clientes group by cliente_id; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    aggregate = next(node for node in result.nodes if node.kind == "Aggregate")
    assert aggregate.status == "parcial"
    assert aggregate.params["group_by"] == ["cliente_id"]
    assert aggregate.params["aggregations"] == [
        {"field": "saldo", "operation": "Sum", "output": "total"},
        {"field": "saldo", "operation": "Average", "output": "promedio"},
        {"field": "saldo", "operation": "Average", "output": "media"},
    ]
    assert aggregate.params["input_types"] == {"cliente_id": "Integer", "saldo": "Double"}
    assert aggregate.params["output_order"] == ["cliente_id", "total", "promedio", "media"]
    assert aggregate.params["source_params"]["outputs"] == ["WORK.out"]
    assert aggregate.evidence
    assert "missing" in " ".join(aggregate.notes).lower()
    assert [(edge.src, edge.dst) for edge in result.edges] == [
        ("op00001", "op00002"),
        ("op00002", "w00001"),
    ]


def test_grouped_min_max_map_with_demonstrated_numeric_measure():
    source = (
        "proc sql; create table work.out as "
        "select cliente_id, min(saldo) as min_saldo, max(saldo) as max_saldo "
        "from ejemplo_lz.clientes group by cliente_id; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = [
        Column("cliente_id", "Integer", source="catalog"),
        Column("saldo", "Double", source="catalog"),
    ]

    result = map_graph(graph)

    aggregate = next(node for node in result.nodes if node.kind == "Aggregate")
    assert aggregate.params["aggregations"] == [
        {"field": "saldo", "operation": "Minimum", "output": "min_saldo"},
        {"field": "saldo", "operation": "Maximum", "output": "max_saldo"},
    ]
    assert aggregate.params["input_types"] == {"cliente_id": "Integer", "saldo": "Double"}
    assert aggregate.params["output_order"] == ["cliente_id", "min_saldo", "max_saldo"]
    serialized = serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    aggregate_dfw = next(node for node in serialized if node["component"]["type"] == "aggregate")
    operations = aggregate_dfw["component"]["properties"]["configuration"]["operations"]
    assert [operation["operation"] for operation in operations] == ["MIN", "MAX"]


def test_min_max_reject_fields_without_demonstrated_numeric_types():
    source = (
        "proc sql; create table work.out as "
        "select region, min(amount) as MIN_AMOUNT from sales group by region; quit;"
    )
    for amount_type, amount_source in (
        (None, "catalog"),
        ("String", "catalog"),
        ("Double", "unknown"),
    ):
        compiled, _ = compile_project({"p.sas": source})
        graph = compiled["p.sas"].plan.graph
        graph.operator("op00001").schema = [
            Column("region", "String", source="catalog"),
            Column("amount", amount_type, source=amount_source),
        ]

        result = map_graph(graph)

        aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")
        assert aggregate.status == "pendiente"
        assert "tipo numérico demostrado" in aggregate.notes[0]


def test_scalar_min_max_use_qlik_script_only_with_demonstrated_numeric_types():
    source = (
        "proc sql; create table work.out as "
        "select min(amount) as MIN_AMOUNT, max(amount) as MAX_AMOUNT from sales; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = [Column("amount", "Double", source="catalog")]

    result = map_graph(graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    assert "Min([amount]) as [MIN_AMOUNT]" in script.params["script"]
    assert "Max([amount]) as [MAX_AMOUNT]" in script.params["script"]
    assert "Group By" not in script.params["script"]
    serialize_local_dfw(result)


def test_grouped_count_star_uses_qlik_script_only_for_direct_source():
    source = (
        "proc sql; create table work.out as "
        "select cliente_id, count(*) as cantidad "
        "from ejemplo_lz.clientes group by cliente_id; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    source_id = script.params["input_order"][0]
    assert script.status == "parcial"
    assert script.params["script"] == (
        f"LOCAL_ONLY_{script.id}:\n"
        "NoConcatenate\n"
        "LOAD\n"
        "    [cliente_id],\n"
        "    Count(1) as [cantidad]\n"
        f"Resident [LOCAL_ONLY_{source_id}]\n"
        "Group By [cliente_id];\n"
        f"Drop Table [LOCAL_ONLY_{source_id}];"
    )
    assert any(
        node["component"]["type"] == "script"
        for node in serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    )
    assert "missing/NULL" in " ".join(script.notes)
    dfw = serialize_local_dfw(result)
    serialized = next(
        node for node in dfw["dataflow"]["graph"]["nodes"] if node["component"]["type"] == "script"
    )
    configuration = serialized["component"]["properties"]["configuration"]
    assert configuration["script"] == script.params["script"]
    assert configuration["$state"] == "CONFIGURED"
    assert configuration["schemaEntityId"]


def test_aggregate_stays_pending_without_proven_types_or_supported_expressions():
    queries = (
        "select ciudad, sum(total) as total from ventas group by ciudad",
        "select cliente_id, sum(saldo + 1) as total from ejemplo_lz.clientes group by cliente_id",
        "select campo_inexistente, sum(saldo) as total from ejemplo_lz.clientes group by campo_inexistente",
        "select cliente_id, sum(nombre) as total from ejemplo_lz.clientes group by cliente_id",
        "select sum(saldo) as total, cliente_id from ejemplo_lz.clientes group by cliente_id",
        "select sum(saldo + 1) as total from ejemplo_lz.clientes",
    )
    for query in queries:
        compiled, _ = compile_project(
            {"p.sas": f"proc sql; create table work.out as {query}; quit;"}
        )

        result = map_graph(compiled["p.sas"].plan.graph)

        aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")
        assert aggregate.status == "pendiente"
        assert aggregate.notes[0]


def test_scalar_count_star_uses_qlik_script_on_direct_source():
    source = "proc sql; create table work.out as select count(*) as cantidad from clientes; quit;"
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    source_id = script.params["input_order"][0]
    assert script.params["script"] == (
        f"LOCAL_ONLY_{script.id}:\n"
        "NoConcatenate\n"
        "LOAD\n"
        "    Count(1) as [cantidad]\n"
        f"Resident [LOCAL_ONLY_{source_id}]\n"
        f"Drop Table [LOCAL_ONLY_{source_id}];"
    )


def test_count_star_matches_normalized_output_order_without_changing_alias_case():
    source = (
        "proc sql; create table work.out as select cliente_id, count(*) as TOTAL "
        "from clientes group by cliente_id; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    assert "Count(1) as [TOTAL]" in script.params["script"]


def test_count_star_can_share_script_with_sum_when_input_types_are_proven():
    source = (
        "proc sql; create table work.out as "
        "select region, count(*) as N_ROWS, sum(amount) as TOTAL, "
        "avg(amount) as AVERAGE, mean(amount) as MEAN_VALUE "
        "from sales group by region; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = [
        Column("region", "String", source="catalog"),
        Column("amount", "Double", source="catalog"),
    ]

    result = map_graph(graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    assert script.status == "parcial"
    assert "Count(1) as [N_ROWS]" in script.params["script"]
    assert "Sum([amount]) as [TOTAL]" in script.params["script"]
    assert "Avg([amount]) as [AVERAGE]" in script.params["script"]
    assert "Avg([amount]) as [MEAN_VALUE]" in script.params["script"]
    assert "Group By [region];" in script.params["script"]
    serialized = serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    assert any(node["component"]["type"] == "script" for node in serialized)


def test_count_star_with_sum_uses_sql_numeric_requirement_as_candidate():
    source = (
        "proc sql; create table work.out as "
        "select region, count(*) as rows, sum(amount) as total "
        "from sales group by region; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    aggregate = next(node for node in result.nodes if node.kind == "Script")
    assert aggregate.status == "parcial"
    assert "Count(1)" in aggregate.params["script"]
    assert "Sum([amount])" in aggregate.params["script"]


def test_count_star_with_sum_rejects_a_proven_non_numeric_field():
    source = (
        "proc sql; create table work.out as "
        "select region, count(*) as rows, sum(amount) as total "
        "from sales group by region; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = [
        Column("region", "String", source="catalog"),
        Column("amount", "String", source="catalog"),
    ]

    result = map_graph(graph)

    aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")
    assert "tipo numérico demostrado para amount" in aggregate.notes[0]


def test_scalar_sum_uses_qlik_script_without_group_by_when_input_type_is_proven():
    source = (
        "proc sql; create table work.out as "
        "select sum(amount) as TOTAL, mean(amount) as AVERAGE from sales; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    graph.operator("op00001").schema = [Column("amount", "Double", source="catalog")]

    result = map_graph(graph)

    script = next(node for node in result.nodes if node.kind == "Script")
    assert script.status == "parcial"
    assert "Sum([amount]) as [TOTAL]" in script.params["script"]
    assert "Avg([amount]) as [AVERAGE]" in script.params["script"]
    assert "Group By" not in script.params["script"]
    serialized = serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    assert any(node["component"]["type"] == "script" for node in serialized)


def test_scalar_sum_stays_pending_without_a_proven_input_schema():
    source = (
        "proc sql; create table work.out as select sum(amount) as TOTAL from unknown_sales; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")
    assert "requiere esquema tipado" in aggregate.notes[0]


def test_scalar_sum_can_read_the_named_output_of_a_mapped_filter():
    source = (
        "proc sql; create table work.out as "
        "select sum(amount) as TOTAL from sales where region = 'WEST'; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    aggregate = next(operator for operator in graph.operators() if operator.kind == "aggregate")
    filter_id = graph.predecessors(aggregate.id)[0]
    graph.operator(filter_id).schema = [
        Column("region", "String", source="catalog"),
        Column("amount", "Double", source="catalog"),
    ]

    result = map_graph(graph)

    script = next(node for node in result.nodes if node.id == aggregate.id)
    assert script.kind == "Script"
    assert f"Resident [LOCAL_ONLY_{filter_id}]" in script.params["script"]
    serialized = serialize_local_dfw(result)["dataflow"]["graph"]["nodes"]
    assert any(node["label"] == f"LOCAL_ONLY_{filter_id}" for node in serialized)


def test_scalar_aggregates_route_correlated_sql_filters_into_qlik_script():
    source = (
        "proc import datafile='sales.csv' out=work.sales dbms=csv replace; run; "
        "proc sql; "
        "create table work.web as select count(*) as WEB_ROWS, "
        "sum(amount) as WEB_TOTAL, min(amount) as WEB_MIN, max(amount) as WEB_MAX from sales "
        "where region = 'WEST'; "
        "create table work.other as select count(*) as OTHER_ROWS, "
        "sum(amount) as OTHER_TOTAL, min(amount) as OTHER_MIN, "
        "max(amount) as OTHER_MAX from sales "
        "where region <> 'WEST'; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})
    graph = compiled["p.sas"].plan.graph
    source_operator = next(
        operator for operator in graph.operators() if operator.kind == "read_file"
    )
    source_operator.schema = [
        Column("region", "String", source="file_header"),
        Column("amount", "Double", source="file_header"),
    ]
    branch_map = next(operator for operator in graph.operators() if operator.kind == "map")

    result = map_graph(graph)

    scripts = [node for node in result.nodes if node.kind == "Script"]
    assert len(scripts) == 2
    assert any("Count(1) as [WEB_ROWS]" in node.params["script"] for node in scripts)
    assert any("Count(1) as [OTHER_ROWS]" in node.params["script"] for node in scripts)
    assert all("Sum([amount])" in node.params["script"] for node in scripts)
    assert all("Min([amount])" in node.params["script"] for node in scripts)
    assert all("Max([amount])" in node.params["script"] for node in scripts)
    expected_tables = {
        f"LOCAL_ONLY_{branch_map.id}:branch:1",
        f"LOCAL_ONLY_{branch_map.id}:branch:2",
    }
    assert expected_tables == {
        next(
            line.strip().split("Resident [", 1)[1].split("]", 1)[0]
            for line in node.params["script"].splitlines()
            if "Resident [" in line
        )
        for node in scripts
    }
    serialized = serialize_local_dfw(result)
    assert (
        len(
            [
                node
                for node in serialized["dataflow"]["graph"]["nodes"]
                if node["component"]["type"] == "script"
            ]
        )
        == 2
    )


def test_count_field_stays_pending_due_to_missing_semantics():
    source = (
        "proc sql; create table work.out as "
        "select grupo, count(valor) as cantidad "
        "from ejemplo_lz.clientes group by grupo; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)
    aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")

    assert aggregate.status == "pendiente"
    assert "COUNT(campo) omite los valores missing SAS" in aggregate.notes[0]
