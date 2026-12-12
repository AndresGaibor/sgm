from sgm.compile import compile_project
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
    assert aggregate.params["input_types"] == {
        "cliente_id": "Integer",
        "saldo": "Double",
    }
    assert aggregate.params["output_order"] == ["cliente_id", "total", "promedio", "media"]
    assert aggregate.params["source_params"]["outputs"] == ["WORK.out"]
    assert aggregate.evidence
    assert "missing" in " ".join(aggregate.notes).lower()
    assert [(edge.src, edge.dst) for edge in result.edges] == [
        ("op00001", "op00002"),
        ("op00002", "w00001"),
    ]


def test_aggregate_stays_pending_without_proven_types_or_supported_expressions():
    queries = (
        "select ciudad, sum(total) as total from ventas group by ciudad",
        "select cliente_id, count(*) as cantidad from ejemplo_lz.clientes group by cliente_id",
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


def test_count_star_and_count_field_stay_pending_for_different_semantic_reasons():
    expected = {
        "count(*)": "COUNT(*) cuenta todas las filas",
        "count(valor)": "COUNT(campo) omite los valores missing SAS",
    }
    for expression, reason in expected.items():
        source = (
            "proc sql; create table work.out as "
            f"select grupo, {expression} as cantidad from ejemplo_lz.clientes group by grupo; quit;"
        )
        compiled, _ = compile_project({"p.sas": source})

        result = map_graph(compiled["p.sas"].plan.graph)
        aggregate = next(node for node in result.nodes if node.kind == "Pending:aggregate")

        assert aggregate.status == "pendiente"
        assert reason in aggregate.notes[0]


def test_min_and_max_map_to_qlik_minimum_and_maximum_operations():
    source = (
        "proc sql; create table work.out as "
        "select cliente_id, min(saldo) as minimo, max(saldo) as maximo "
        "from ejemplo_lz.clientes group by cliente_id; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    result = map_graph(compiled["p.sas"].plan.graph)

    aggregate = next(node for node in result.nodes if node.kind == "Aggregate")
    assert aggregate.params["aggregations"] == [
        {"field": "saldo", "operation": "Minimum", "output": "minimo"},
        {"field": "saldo", "operation": "Maximum", "output": "maximo"},
    ]
