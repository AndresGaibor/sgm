import pytest

from sgm.qlik_dataflow_dfw_processors import component_for_node
from sgm.qlik_dataflow_models import DataFlowNode


@pytest.mark.parametrize(
    ("kind", "params", "component", "configuration"),
    [
        (
            "Filter",
            {"expression": "amount >= 10"},
            "filter",
            {
                "filters": [
                    {
                        "columnName": "amount",
                        "function": "EMPTY",
                        "operator": "GREATER_OR_EQUAL",
                        "compareWith": "VALUE",
                        "value": "10",
                        "columnToCompareWith": "",
                    }
                ],
                "logicalOpType": "ALL",
                "$state": "CONFIGURED",
            },
        ),
        (
            "Remove fields",
            {"names": ["secret"]},
            "field-remover",
            {
                "selectors": [
                    {"$path_name": "secret", "path": "secret", "selected": True}
                ],
                "$state": "CONFIGURED",
            },
        ),
        (
            "Calculate fields",
            {"fields": [{"name": "total", "expression": "[amount] + 1"}]},
            "calculate-fields",
            {
                "calculateFields": [
                    {
                        "newColumnName": "total",
                        "expressionStatement": "[amount] + 1",
                        "anchorColumn": "",
                        "rightOfAnchor": False,
                        "fieldReferences": [],
                    }
                ],
                "$state": "CONFIGURED",
            },
        ),
        (
            "Join",
            {
                "join_type": "inner",
                "conditions": [{"left_key": "id", "right_key": "customer_id"}],
            },
            "join",
            {
                "joinFunction": "INNER_JOIN",
                "conditions": [
                    {
                        "leftKey": "id",
                        "rightKey": "customer_id",
                        "keepBothKeysInOutput": False,
                    }
                ],
                "$state": "CONFIGURED",
            },
        ),
        (
            "Union",
            {"union_all": True},
            "union",
            {"unionAll": True, "$state": "CONFIGURED"},
        ),
        (
            "Sort",
            {"fields": [{"name": "amount", "order": "descending"}]},
            "sort",
            {
                "sortFields": [{"fieldPath": "amount", "sortOrder": "DESCENDING"}],
                "$state": "CONFIGURED",
            },
        ),
        (
            "Aggregate",
            {
                "group_by": ["branch"],
                "aggregations": [
                    {"field": "amount", "operation": "Sum", "output": "total"}
                ],
            },
            "aggregate",
            {
                "groupBy": [{"fieldPath": "branch"}],
                "operations": [
                    {
                        "operation": "SUM",
                        "fieldPaths": ["amount"],
                        "outputFieldPath": "total",
                    }
                ],
                "$state": "CONFIGURED",
            },
        ),
    ],
)
def test_processor_configurations_match_observed_dfw_shapes(kind, params, component, configuration):
    node = DataFlowNode("node", kind, params, "parcial")

    actual_component, actual_configuration = component_for_node(node)

    assert actual_component == component
    assert actual_configuration == configuration


def test_filter_string_literal_is_serialized_without_sas_quote_delimiters():
    node = DataFlowNode("filter", "Filter", {"expression": "status = 'A''B'"}, "parcial")

    _, configuration = component_for_node(node)

    assert configuration["filters"][0]["value"] == "A'B"
