"""Referencias a macrovariables sin resolver."""

from __future__ import annotations

from sgm.frontend.macro_refs import protect, refs_en, restore


def test_protege_en_codigo_y_comillas_dobles_pero_no_en_simples() -> None:
    texto, mapa = protect("where f = \"&fecha\" and g > &n. and h = '&lit'")

    assert texto == "where f = \"SGMV_FECHA__\" and g > SGMV_N__ and h = '&lit'"
    assert mapa == {"SGMV_FECHA__": "fecha", "SGMV_N__": "n"}


def test_restore_invierte_con_el_render_dado() -> None:
    texto, _ = protect("x = &Anio + 1")

    assert restore(texto, lambda n: f"$({n})") == "x = $(anio) + 1"


def test_refs_en_recorre_parametros_anidados() -> None:
    params = {"sql": "select &a. from t", "cols": [{"expr": "SGMV_B__"}], "n": 3}

    assert refs_en(params) == {"a", "b"}


def test_operador_con_referencia_sin_resolver_guarda_macro_refs() -> None:
    from sgm.ir.builder import Builder
    from sgm.ir.models import Evidence, Graph

    b = Builder(Graph())
    op = b.op("exec_sql", {"sql": "delete from t where d = '&fecha'"}, Evidence("p.sas", 1, 1, "x"))

    assert op.params["macro_refs"] == ["fecha"]
