"""PROC SQL sobre WORK: `drop table`, `insert` y `delete` dejan de ser huecos."""

from __future__ import annotations

from sgm.compile import compile_project
from sgm.ir.models import Operator


def _ops(sas: str) -> list[Operator]:
    compiled, _ = compile_project({"p.sas": sas})
    return compiled["p.sas"].plan.graph.operators()


def _de(kind: str, ops: list[Operator]) -> list[Operator]:
    return [op for op in ops if op.kind == kind]


def test_drop_table_es_un_operador_drop_con_sus_tablas() -> None:
    ops = _ops("proc sql;\ndrop table work.t1;\nquit;\n")

    [drop] = _de("drop", ops)
    assert drop.params["tables"] == ["WORK.t1"]
    assert drop.status == "soportado"
    assert not _de("unsupported", ops)


def test_insert_select_agrega_filas_con_union_append_to() -> None:
    ops = _ops(
        "proc sql;\ncreate table work.t as select a from lib.s;\n"
        "insert into work.t select a from lib.u;\nquit;\n"
    )

    [union] = [op for op in _de("union", ops) if op.params.get("append_to")]
    assert union.params["append_to"] == "WORK.t"
    assert union.params["outputs"] == ["WORK.t"]
    assert not _de("unsupported", ops)


def test_insert_values_lee_filas_en_linea() -> None:
    ops = _ops(
        "proc sql;\ncreate table work.t (a num, b char(3));\n"
        "insert into work.t values (1, 'x') values (2, 'y');\nquit;\n"
    )

    vacia, inline = _de("read_inline", ops)
    assert vacia.params["rows"] == [] and vacia.params["columns"] == ["a", "b"]
    assert inline.params["rows"] == [["1", "'x'"], ["2", "'y'"]]
    assert "insert into work.t" in inline.params["statement"]
    assert [op for op in _de("union", ops) if op.params.get("append_to") == "WORK.t"]


def test_delete_from_filtra_con_la_negacion_y_reescribe_la_tabla() -> None:
    ops = _ops("proc sql;\ndelete from work.t where a > 5 and b = 'x';\nquit;\n")

    [filtro] = _de("filter", ops)
    assert filtro.params["expression"] == "NOT (a > 5 and b = 'x')"
    assert filtro.params["outputs"] == ["WORK.t"]
    assert not _de("unsupported", ops)


def test_delete_sin_where_vacia_la_tabla() -> None:
    [filtro] = _de("filter", _ops("proc sql;\ndelete from work.t;\nquit;\n"))

    assert filtro.params["expression"] == "1 = 0"


def test_tabla_con_nombre_de_macro_sigue_siendo_hueco() -> None:
    ops = _ops("proc sql;\ninsert into &destino. values (1);\ndelete from &destino.;\nquit;\n")

    assert not _de("read_inline", ops) and not _de("filter", ops)
    assert len(_de("unsupported", ops)) == 2
