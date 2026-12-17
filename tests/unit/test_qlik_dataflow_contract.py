import json

import pytest

from sgm.compile import compile_project
from sgm.qlik.dataflow.contract import serialize_translation
from sgm.qlik.dataflow.models import DataFlowGraph, DataFlowNode
from sgm.qlik.dataflow.traduccion import map_graph


def test_validator_contract_serializes_nodes_connections_evidence_and_pending_issues():
    source = (
        "proc sql; create table work.out as select ciudad, sum(total + 1) as ventas "
        "from ventas where total > 100 group by ciudad; quit;"
    )
    compiled, _ = compile_project({"p.sas": source})

    contract = serialize_translation(map_graph(compiled["p.sas"].plan.graph))

    assert contract["contract"] == "sgm.qlik-dataflow.translation"
    assert contract["contract_version"] == "1.0.0"
    assert contract["status"] == "pending"
    assert [node["kind"] for node in contract["nodes"]] == [
        "Source",
        "Filter",
        "Pending:aggregate",
        "Target",
    ]
    assert contract["nodes"][2]["status"] == "pending"
    assert contract["nodes"][2]["evidence"][0]["file"] == "p.sas"
    assert contract["connections"] == [
        {"source": "op00001", "target": "op00002", "dataset": "(interno)"},
        {"source": "op00002", "target": "op00003", "dataset": "(interno)"},
        {"source": "op00003", "target": "w00001", "dataset": "WORK.out"},
    ]
    assert any(
        issue["code"] == "QDF_PENDING_AGGREGATE"
        and issue["severity"] == "error"
        and issue["node_id"] == "op00003"
        and "tipos" in issue["message"].lower()
        for issue in contract["issues"]
    )
    assert any(
        issue["code"] == "QDF_PARTIAL_FILTER" and issue["severity"] == "warning"
        for issue in contract["issues"]
    )
    assert json.loads(json.dumps(contract)) == contract


def test_contract_schema_documents_required_envelope_and_evidence_fields():
    with open("schemas/qlik-dataflow/translation.schema.json", encoding="utf-8") as file:
        schema = json.load(file)

    assert schema["properties"]["contract"]["const"] == "sgm.qlik-dataflow.translation"
    assert set(schema["required"]) == {
        "contract",
        "contract_version",
        "status",
        "nodes",
        "connections",
        "issues",
    }
    assert set(schema["$defs"]["evidence"]["required"]) == {
        "file",
        "line_start",
        "line_end",
        "label",
        "call",
    }


def test_pending_node_without_note_gets_a_structural_issue():
    graph = DataFlowGraph(
        nodes=[DataFlowNode(id="n1", kind="Pending:derive", params={}, status="pendiente")],
        edges=[],
    )

    issue = serialize_translation(graph)["issues"][0]

    assert issue["code"] == "QDF_PENDING_REASON_MISSING"
    assert issue["severity"] == "error"
    assert issue["node_id"] == "n1"


def test_v1_contract_rejects_graphs_that_require_source_ports():
    source = """data work.low work.high;
      set work.input;
      if amount < 2 then output work.low;
      else output work.high;
    run;"""
    compiled, _ = compile_project({"p.sas": source})
    graph = map_graph(compiled["p.sas"].plan.graph)

    with pytest.raises(ValueError, match="1\\.0\\.0.*puertos"):
        serialize_translation(graph)
