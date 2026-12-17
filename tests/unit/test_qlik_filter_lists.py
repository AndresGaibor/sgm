"""Filtros planos de listas y rangos."""

from sgm.qlik.dataflow.filter_lists import list_filter_configuration


def test_in_preserves_literals_and_commas():
    result = list_filter_configuration("ciudad in ('Villa Norte', 'San José, Centro')")
    assert result["logicalOpType"] == "ANY"
    assert [item["value"] for item in result["filters"]] == ["Villa Norte", "San José, Centro"]


def test_between_is_inclusive():
    result = list_filter_configuration("saldo between -2.5 and 10")
    assert result["logicalOpType"] == "ALL"
    assert [item["operator"] for item in result["filters"]] == [
        "GREATER_OR_EQUAL", "LOWER_OR_EQUAL"
    ]


def test_rejects_dynamic_and_mixed_values():
    for expression in ("x in (1, variable)", "x in (1, '2')", "x between 1 and y", "x not in (1)"):
        assert list_filter_configuration(expression) is None
