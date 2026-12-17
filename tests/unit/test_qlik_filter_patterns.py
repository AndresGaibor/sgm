"""Predicados de texto y missing para DataFlow."""

from sgm.qlik.dataflow.filter_patterns import extended_filter_configuration


def test_like_translates_sql_wildcards():
    result = extended_filter_configuration("codigo like 'PRD-10_'")
    assert result["filters"][0]["operator"] == "MATCH_REGEX"
    assert result["filters"][0]["value"] == r"^PRD\-10.$"


def test_missing_and_boolean_conditions():
    result = extended_filter_configuration("saldo is missing or ciudad is missing")
    assert result["logicalOpType"] == "ANY"
    assert [f["operator"] for f in result["filters"]] == ["IS_NULL", "IS_NULL"]
    assert extended_filter_configuration("not missing(saldo)")["filters"][0]["operator"] == (
        "IS_NOT_NULL"
    )


def test_mixed_boolean_and_dynamic_patterns_remain_pending():
    assert extended_filter_configuration("x like patron") is None
    assert extended_filter_configuration("x not like 'A%'") is None
    assert extended_filter_configuration("(x like 'A%' or y = 1) and z = 2") is None
