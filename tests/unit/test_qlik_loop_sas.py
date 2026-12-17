from sgm.ir.models import Operator
from sgm.qlik.dataflow.loop_sas import loop_candidate


def test_iterative_addition_preserves_index():
    operator = Operator("op", "unsupported", {
        "reason": "DO_LIMITE_NO_CONSTANTE", "statement": "DO i = 1 TO n",
        "body": ["x = x + 2"],
    })
    node = loop_candidate(operator, ["source"])
    assert node is not None
    assert "Floor([n])" in node.params["script"]
    assert "as [i]" in node.params["script"]
    assert node.status == "parcial"


def test_until_runs_at_least_once_and_rejects_complex_body():
    operator = Operator("op", "unsupported", {
        "reason": "DO_WHILE_UNTIL", "statement": "DO UNTIL (x >= 10)",
        "body": ["x = x + 3"],
    })
    node = loop_candidate(operator, ["source"])
    assert node is not None
    assert "RangeMax(1," in node.params["script"]
    operator.params["body"].append("output")
    assert loop_candidate(operator, ["source"]) is None


def test_while_rejects_nonprogressing_multiplier():
    operator = Operator("op", "unsupported", {
        "reason": "DO_WHILE_UNTIL", "statement": "DO WHILE (x < 10)",
        "body": ["x = x * 1"],
    })
    assert loop_candidate(operator, ["source"]) is None
    operator.params["body"] = ["x = x * 2"]
    assert loop_candidate(operator, ["source"]) is not None
