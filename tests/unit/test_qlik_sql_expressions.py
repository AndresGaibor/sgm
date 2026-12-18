import pytest

from sgm.qlik.dataflow.project import translate_program


@pytest.mark.parametrize(("expression", "expected"), [
    ("case when x > 2 then x - 2 else 0 end", "If("),
    ("round(x - (y + z), '0.01')", "Round("),
])
def test_sql_projection_expressions(expression, expected):
    source = f"proc sql; create table work.b as select {expression} as resultado from work.a; quit;"
    result = translate_program("p", source, [(1, "archivo")], "sas")
    assert result.error is None
    assert len(result.serializable) == 1
    assert "Calculate fields" in result.serializable[0].kinds
    assert expected in str(result.serializable[0].document)


def test_unknown_sql_function_remains_pending():
    source = "proc sql; create table work.b as select mystery(x) as y from work.a; quit;"
    result = translate_program("p", source, [(1, "archivo")], "sas")
    assert not result.serializable
