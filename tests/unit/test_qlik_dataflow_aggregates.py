from sgm.compile import compile_project
from sgm.qlik_dataflow import map_graph
from sgm.qlik_dataflow_dfw import serialize_local_dfw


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
        "    Count(*) as [cantidad]\n"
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
        node
        for node in dfw["dataflow"]["graph"]["nodes"]
        if node["component"]["type"] == "script"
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
        "select sum(saldo) as total from ejemplo_lz.clientes",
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
        "    Count(*) as [cantidad]\n"
        f"Resident [LOCAL_ONLY_{source_id}]\n"
        f"Drop Table [LOCAL_ONLY_{source_id}];"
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
