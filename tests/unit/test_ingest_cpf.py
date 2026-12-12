import json

import pytest

from sgm.ingest.cpf import parse_cpf_json


def _cpf_document():
    return {
        "version": 2,
        "type": "job",
        "id": "root",
        "steps": [
            {
                "id": "source_code",
                "type": "code",
                "parameters": {"code": "data work.source; run;"},
            },
            {
                "id": "subflow",
                "type": "job",
                "steps": [
                    {
                        "id": "transform_code",
                        "type": "code",
                        "parameters": {"code": "proc sort data=work.source; run;"},
                    }
                ],
                "ports": [],
                "connectors": [],
            },
        ],
        "ports": [
            {"id": "source_out", "type": "output", "properties": {"parent": "source_code"}},
            {"id": "subflow_in", "type": "input", "properties": {"parent": "subflow"}},
        ],
        "connectors": [
            {
                "id": "link",
                "sources": [{"value": "source_out"}],
                "targets": [{"value": "subflow_in"}],
            }
        ],
    }


def test_parse_cpf_preserves_nested_steps_and_port_connectors():
    project = parse_cpf_json(json.dumps(_cpf_document()))

    assert project.root.kind == "job"
    assert [node.id for node in project.root.steps] == ["source_code", "subflow"]
    assert project.root.connectors[0].sources == ("source_out",)
    assert project.root.connectors[0].targets == ("subflow_in",)
    assert project.root.ports[0].parent == "source_code"


def test_parse_cpf_extracts_code_blocks_with_container_path():
    project = parse_cpf_json(json.dumps(_cpf_document()))

    assert [(block.path, block.source) for block in project.code_blocks()] == [
        (("root", "source_code"), "data work.source; run;"),
        (("root", "subflow", "transform_code"), "proc sort data=work.source; run;"),
    ]


def test_node_inventory_reports_types_and_parameter_names_without_values():
    document = _cpf_document()
    document["steps"].append(
        {
            "id": "query_step",
            "type": "query",
            "parameters": {
                "columns": [{"name": "customer_id"}],
                "serializedData": {"credential": "synthetic-secret"},
            },
        }
    )

    project = parse_cpf_json(json.dumps(document))
    query_node = project.root.steps[-1]
    query_summary = next(
        summary for summary in project.node_inventory() if summary.kind == "query"
    )

    assert query_node.parameter_keys == ("columns", "serializedData")
    assert not hasattr(query_node, "parameters")
    assert query_summary.count == 1
    assert query_summary.parameter_keys == ("columns", "serializedData")


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ("not-json", "JSON"),
        ({"version": 1, "type": "job", "id": "root", "steps": []}, "versión 2"),
        (
            {
                **_cpf_document(),
                "connectors": [
                    {"id": "bad", "sources": [{"value": "missing"}], "targets": []}
                ],
            },
            "puerto",
        ),
    ],
)
def test_parse_cpf_rejects_invalid_json_version_or_connector(document, message):
    source = document if isinstance(document, str) else json.dumps(document)

    with pytest.raises(ValueError, match=message):
        parse_cpf_json(source)


def test_code_is_read_from_task_query_and_import_steps_not_only_code_steps():
    document = _cpf_document()
    document["steps"] = [
        {"id": "t", "type": "task", "parameters": {"code": "proc print; run;"}},
        {"id": "q", "type": "query", "parameters": {"code": "proc sql; quit;"}},
        {"id": "i", "type": "import", "parameters": {"code": "proc import; run;"}},
        {"id": "d", "type": "task", "parameters": {"server": "x"}},
    ]
    document["ports"], document["connectors"] = [], []

    project = parse_cpf_json(json.dumps(document))

    assert [block.source for block in project.code_blocks()] == [
        "proc print; run;",
        "proc sql; quit;",
        "proc import; run;",
    ]


def test_data_nodes_are_valid_port_parents_and_do_not_produce_code():
    document = _cpf_document()
    document["nodes"] = [{"id": "dataset", "type": "data", "label": "WORK.X"}]
    document["ports"].append({"id": "data_in", "type": "input", "properties": {"parent": "dataset"}})

    project = parse_cpf_json(json.dumps(document))

    assert project.root.data_ids == ("dataset",)
    assert [block.path[-1] for block in project.code_blocks()] == ["source_code", "transform_code"]


def test_code_blocks_follow_connector_dependencies_not_list_order():
    document = _cpf_document()
    document["steps"] = [
        {"id": "second", "type": "code", "parameters": {"code": "second"}},
        {"id": "first", "type": "code", "parameters": {"code": "first"}},
    ]
    document["ports"] = [
        {"id": "first_out", "type": "output", "properties": {"parent": "first"}},
        {"id": "second_in", "type": "input", "properties": {"parent": "second"}},
    ]
    document["connectors"] = [
        {"id": "l", "sources": [{"value": "first_out"}], "targets": [{"value": "second_in"}]}
    ]

    project = parse_cpf_json(json.dumps(document))

    assert [block.source for block in project.code_blocks()] == ["first", "second"]


def test_execution_order_orders_through_data_nodes_and_survives_cycles():
    document = _cpf_document()
    document["steps"] = [
        {"id": "b", "type": "code", "parameters": {"code": "b"}},
        {"id": "a", "type": "code", "parameters": {"code": "a"}},
    ]
    document["nodes"] = [{"id": "ds", "type": "data"}]
    document["ports"] = [
        {"id": "a_out", "type": "output", "properties": {"parent": "a"}},
        {"id": "ds_in", "type": "input", "properties": {"parent": "ds"}},
        {"id": "ds_out", "type": "output", "properties": {"parent": "ds"}},
        {"id": "b_in", "type": "input", "properties": {"parent": "b"}},
    ]
    document["connectors"] = [
        {"id": "1", "sources": [{"value": "a_out"}], "targets": [{"value": "ds_in"}]},
        {"id": "2", "sources": [{"value": "ds_out"}], "targets": [{"value": "b_in"}]},
    ]
    assert [n.id for n in parse_cpf_json(json.dumps(document)).root.execution_order()] == ["a", "b"]

    document["connectors"].append(
        {"id": "3", "sources": [{"value": "b_in"}], "targets": [{"value": "a_out"}]}
    )
    assert sorted(n.id for n in parse_cpf_json(json.dumps(document)).root.execution_order()) == [
        "a",
        "b",
    ]


def test_code_blocks_respect_parameter_dependencies_without_connectors():
    document = _cpf_document()
    document["steps"] = [
        {"id": "late", "type": "code", "parameters": {"code": "late", "dependencies": ["early"]}},
        {"id": "early", "type": "code", "parameters": {"code": "early"}},
    ]
    document["ports"], document["connectors"] = [], []

    project = parse_cpf_json(json.dumps(document))

    assert [block.source for block in project.code_blocks()] == ["early", "late"]
    assert project.root.steps[0].dependencies == ("early",)


def test_dependencies_on_unknown_steps_are_ignored_and_cycles_survive():
    document = _cpf_document()
    document["steps"] = [
        {"id": "a", "type": "code", "parameters": {"code": "a", "dependencies": ["b", "x"]}},
        {"id": "b", "type": "code", "parameters": {"code": "b", "dependencies": ["a"]}},
    ]
    document["ports"], document["connectors"] = [], []

    project = parse_cpf_json(json.dumps(document))

    assert sorted(block.source for block in project.code_blocks()) == ["a", "b"]


def test_code_blocks_carry_subflow_labels():
    document = _cpf_document()
    document["steps"][1]["label"] = "Subflujo uno"

    blocks = parse_cpf_json(json.dumps(document)).code_blocks()

    assert blocks[0].labels == ()
    assert blocks[1].labels == ("Subflujo uno",)


def test_fixtures_sinteticos_se_leen_en_orden_de_dependencia():
    from pathlib import Path

    from sgm.ingest.cpf_programa import program_from_cpf

    carpeta = Path(__file__).resolve().parents[1] / "fixtures" / "cpf"
    programa, inicios, origen = program_from_cpf(
        (carpeta / "dependencias_cruzadas.cpf").read_text(encoding="utf-8")
    )

    assert origen == "cpf"
    assert programa.index("data base") < programa.index("data mid") < programa.index("data sal")
    assert len(inicios) == 3
    subflujo = parse_cpf_json((carpeta / "subflujo.cpf").read_text(encoding="utf-8"))
    assert [b.labels for b in subflujo.code_blocks()] == [(), ("Proceso interno",)]
