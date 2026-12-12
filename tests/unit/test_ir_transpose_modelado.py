"""PROC TRANSPOSE: el pivote conserva sus opciones estructuradas para los destinos Qlik."""

from __future__ import annotations

from sgm.compile import compile_project


def _pivote(sas: str):
    compiled, _ = compile_project({"p.sas": sas})
    [op] = [o for o in compiled["p.sas"].plan.graph.operators() if o.kind == "pivot"]
    return op


def test_con_id_es_largo_a_ancho() -> None:
    op = _pivote(
        "proc transpose data=work.t out=work.w prefix=m; by id; id mes; var valor; run;"
    )

    assert op.params["direccion"] == "largo_a_ancho"
    assert (op.params["by_cols"], op.params["id_col"], op.params["var_cols"]) == (
        ["id"], "mes", ["valor"]
    )
    assert op.params["prefix"] == "m" and op.params["name"] == "_NAME_"
    assert op.params["modelado"] is True


def test_sin_id_es_ancho_a_largo_con_nombre_propio() -> None:
    op = _pivote("proc transpose data=work.t out=work.w name=variable; by id; var a b c; run;")

    assert op.params["direccion"] == "ancho_a_largo"
    assert op.params["var_cols"] == ["a", "b", "c"]
    assert op.params["name"] == "variable"
    assert op.params["modelado"] is True


def test_copy_let_o_delimiter_no_quedan_modelados() -> None:
    assert _pivote("proc transpose data=work.t out=work.w; copy x; run;").params["modelado"] is False
    assert _pivote("proc transpose data=work.t out=work.w let; id k; run;").params["modelado"] is False
    assert _pivote(
        "proc transpose data=work.t out=work.w delimiter=_; id k; idlabel l; run;"
    ).params["modelado"] is False


def test_sigue_como_hueco_para_talend() -> None:
    assert _pivote("proc transpose data=work.t out=work.w; var a; run;").status == "hueco"
