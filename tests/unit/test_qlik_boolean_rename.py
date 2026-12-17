"""Condiciones mixtas y renombrado sin esquema completo."""

from sgm.qlik.dataflow.filter_boolean import boolean_filter_nodes
from sgm.qlik.dataflow.rename_fields import rename_fields_nodes


def test_mixed_predicates_preserve_grouping_and_cleanup():
    nodes = boolean_filter_nodes("n", "(a = 1 and b >= 2) or c = 3", [])
    assert [n.kind for n in nodes] == ["Calculate fields", "Filter", "Remove fields"]
    assert "AND" in nodes[0].params["fields"][0]["expression"]
    assert "OR" in nodes[0].params["fields"][0]["expression"]


def test_range_and_prefix_and_reject_dynamic():
    nodes = boolean_filter_nodes("n", "canal like 'T%' and cantidad between 2 and 5", [])
    assert "Left([canal], 1)" in nodes[0].params["fields"][0]["expression"]
    assert boolean_filter_nodes("n", "a = 1 or b = variable", []) is None


def test_rename_independent_pairs_only():
    nodes = rename_fields_nodes("n", {"pairs": [["a", "b"], ["c", "d"]]}, [])
    assert [n.kind for n in nodes] == ["Calculate fields", "Remove fields"]
    assert nodes[1].params["names"] == ["a", "c"]
    assert rename_fields_nodes("n", {"pairs": [["a", "b"], ["b", "a"]]}, []) is None
