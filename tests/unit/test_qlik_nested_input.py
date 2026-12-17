from sgm.qlik.dataflow.expression_special import special_expression


def test_numeric_input_with_left_and_decimal_scale():
    expression, fields = special_expression("INPUT(LEFT(amount), 20.2)")
    assert fields == {"amount"}
    assert "LTrim([amount])" in expression
    assert "10 ^ 2" in expression
    assert "Index(" in expression


def test_numeric_input_rejects_invalid_width():
    assert special_expression("INPUT(LEFT(amount), 33.2)") is None
    assert special_expression("INPUT(amount, 2.31)") is None
