
import pytest

from sgm.compile import compile_project
from sgm.qlik.dataflow.project import translate_program
from sgm.qlik.dataflow.traduccion import map_graph


def _nodes(body):
    compiled, _ = compile_project({"p": body})
    return map_graph(compiled["p"].plan.graph).nodes


@pytest.mark.parametrize("option", ["", "missing "])
def test_freq_terminal_simple(option):
    body = (
        "proc import datafile='input.csv' out=work.ventas dbms=csv replace; run; "
        f"proc freq data=work.ventas; tables region / {option}out=work.fr; run;"
    )
    nodes = _nodes(body)
    script = next(n for n in nodes if n.kind == "Script")
    assert "Group By [region]" in script.params["script"]
    assert "as [PERCENT]" in script.params["script"]
    assert ("Not IsNull" in script.params["script"]) == (not option)
    assert any(n.kind == "Target" for n in nodes)
    result = translate_program("p", body, [(1, "archivo")], "sas")
    assert result.error is None
    assert result.serializable


@pytest.mark.parametrize("tables", [
    "tables region*tipo / out=work.fr;",
    "tables region / out=work.fr outcum;",
    "tables region / out=work.fr; weight peso;",
    "tables region; tables tipo / out=work.fr;",
])
def test_freq_variants_remain_pending(tables):
    nodes = _nodes(f"proc freq data=work.ventas; {tables} run;")
    assert any(n.kind == "Pending:unsupported" for n in nodes)


def test_freq_consumed_output_remains_pending():
    nodes = _nodes(
        "proc freq data=work.ventas; tables region / out=work.fr; run; "
        "data work.next; set fr; run;"
    )
    assert any(n.kind == "Pending:unsupported" for n in nodes)
