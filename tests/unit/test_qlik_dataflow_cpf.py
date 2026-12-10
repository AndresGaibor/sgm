import json

import pytest

from sgm.qlik_dataflow_cpf import parse_cpf_json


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
