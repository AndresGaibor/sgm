from sgm.qlik.dataflow.expressions import _qlik_expression


def test_nested_text_functions_preserve_order():
    result = _qlik_expression("COMPBL(STRIP(UPCASE(name)))")
    assert result == ("ReplaceRegEx(Trim(Upper([name])), ' {2,}', ' ')", {"name"})


def test_nested_text_functions_reject_unknown_inner_and_options():
    assert _qlik_expression("STRIP(UNKNOWN(name))") is None
    assert _qlik_expression("COMPRESS(UPCASE(name), 'x')") is None


def test_nested_numeric_input_in_text_function():
    result = _qlik_expression("COMPRESS(INPUT(LEFT(amount), 10.))")
    assert result is not None
    assert result[1] == {"amount"}
    assert result[0].startswith("PurgeChar(Num#(")
