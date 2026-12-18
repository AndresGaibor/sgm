"""Traductor de expresiones SAS/SQL a Qlik."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from sgm.qlik.expresiones import render
from sgm.qlik.expresiones.registro import PAGINAS

REFERENCIA = Path(__file__).resolve().parents[2] / "docs" / "referencia" / "qlik"


def _qlik(texto: str, **kw) -> str:
    resultado = render(texto, **kw)
    assert resultado.texto is not None, resultado.notas
    return resultado.texto


@pytest.mark.parametrize(
    ("sas", "qlik"),
    [
        ("upcase(nombre)", "Upper([nombre])"),
        ("substr(a, 2, 3)", "Mid([a], 2, 3)"),
        ("tranwrd(a, 'x', 'y')", "Replace([a], 'x', 'y')"),
        ("a || '-' || b", "(([a] & '-') & [b])"),
        ("cats(a, b)", "(Trim([a]) & Trim([b]))"),
        ("compress(a)", "Replace([a], ' ', '')"),
        ("compress(a, '-')", "PurgeChar([a], '-')"),
        ("sum(a, b)", "RangeSum([a], [b])"),
        ("coalesce(a, 0)", "Coalesce([a], 0)"),
        ("a + b * 2", "([a] + ([b] * 2))"),
        ("a ** 2", "([a] ^ 2)"),
        ("round(x, 0.01)", "Round([x], 0.01)"),
        ("mdy(m, d, y)", "MakeDate([y], [m], [d])"),
        ("'01JAN2020'd", "MakeDate(2020, 1, 1)"),
        ("year(f)", "Year([f])"),
        ("today()", "Today()"),
        ("intnx('month', f, -1, 'b')", "MonthStart([f], -1)"),
        ("intnx('month', f, 1, 'e')", "MonthEnd([f], 1)"),
        ("put(n, z5.)", "Num([n], '00000')"),
        ("put(f, yymmdd10.)", "Date([f], 'YYYY-MM-DD')"),
        ("input(t, date9.)", "Date#([t], 'DDMMMYYYY')"),
        ("a in ('x', 'y')", "(Match([a], 'x', 'y') > 0)"),
        ("a not in (1, 2)", "(not (Match([a], 1, 2) > 0))"),
        ("a between 1 and 5", "([a] >= 1 and [a] <= 5)"),
        ("a like 'AB%'", "(WildMatch([a], 'AB*') > 0)"),
        ("case when a > 1 then 'x' when a > 0 then 'y' else 'z' end",
         "If(([a] > 1), 'x', If(([a] > 0), 'y', 'z'))"),
        ("ifn(a > 1, 1, 0)", "If(([a] > 1), 1, 0)"),
        ("qtr(f)", "Quarter([f])"),
        ("n(a, b)", "RangeNumericCount([a], [b])"),
        ("intck('month', a, b)", "((Year([b])*12+Month([b]))-(Year([a])*12+Month([a])))"),
        ("intck('year', a, b)", "(Year([b])-Year([a]))"),
        ("putn(f, 'yymmdd10.')", "Date([f], 'YYYY-MM-DD')"),
    ],
)
def test_traducciones_directas(sas: str, qlik: str) -> None:
    assert _qlik(sas, no_nulas={"a", "b", "f"}) == qlik


def test_referencia_a_macrovariable_en_comillas_dobles_y_en_codigo() -> None:
    assert _qlik('f = "&fecha." and g > &n', no_nulas={"f", "g"}) == (
        "(([f] = '$(fecha)') and ([g] > $(n)))"
    )
    assert _qlik("f = '&lit'", no_nulas={"f"}) == "([f] = '&lit')"


def test_faltantes_segun_el_tipo_de_la_columna() -> None:
    esquema = {"n": "num", "c": "char"}

    assert _qlik("missing(n)", esquema=esquema) == "(IsNull([n]))"
    assert _qlik("c = ''", esquema=esquema) == "(Len(Trim([c])) = 0)"
    assert _qlik("n = .", esquema=esquema) == "(IsNull([n]))"
    assert _qlik("n is not null", esquema=esquema) == "(not (IsNull([n])))"
    assert _qlik("missing(u)") == "((IsNull([u]) or Len(Trim([u])) = 0))"


def test_el_orden_con_faltantes_antepone_el_test_salvo_columna_no_nula() -> None:
    con = render("n < 5", esquema={"n": "num"})
    sin = render("n < 5", esquema={"n": "num"}, no_nulas={"n"})
    mayor = render("n > 5", esquema={"n": "num"})

    desconocida = render("n < 5")

    assert con.texto == "(IsNull([n]) or [n] < 5)" and con.estado == "soportado"
    assert desconocida.estado == "parcial" and "Q-FALTANTES-ORDEN" in desconocida.codigos
    assert sin.texto == "([n] < 5)" and sin.estado == "soportado"
    assert mayor.texto == "([n] > 5)"
    assert _qlik("n <> 3", esquema={"n": "num"}) == "(IsNull([n]) or [n] <> 3)"


def test_monotonic_es_parcial_y_mod_avisa_del_signo() -> None:
    monotonic = render("monotonic()")
    mod = render("mod(a, 3)", no_nulas={"a"})

    assert (monotonic.texto, monotonic.estado) == ("RowNo()", "parcial")
    assert monotonic.codigos == ("P-MONOTONIC-NO-DOCUMENTADA",)
    assert mod.texto == "Mod([a], 3)" and mod.codigos == ("Q-MOD-SIGNO",)


@pytest.mark.parametrize(
    ("sas", "codigo"),
    [
        ("prxmatch('/a/', x)", "Q-FUNCION-SIN-EQUIVALENTE"),
        ("find(a, 'x', 'i')", "Q-FIND-MODIFICADOR"),
        ("put(a, comma12.)", "Q-FORMATO-SIN-EQUIVALENTE"),
        ("intnx('week', f, 1)", "Q-INTNX-INTERVALO"),
        ("a +", "Q-EXPRESION-NO-ENTENDIDA"),
        ("sum(a)", "Q-AGREGADO-EN-EXPRESION"),
        ("'$(x)'", "Q-DOLAR-EN-LITERAL"),
    ],
)
def test_lo_que_no_tiene_equivalencia_queda_pendiente_con_su_codigo(sas: str, codigo: str) -> None:
    resultado = render(sas)

    assert resultado.estado == "pendiente" and resultado.texto is None
    assert resultado.codigos == (codigo,)


def test_las_funciones_de_solo_script_se_rechazan_en_dataflow() -> None:
    assert render("max(a, b)", "script", no_nulas={"a", "b"}).texto == "RangeMax([a], [b])"
    assert render("max(a, b)", "dataflow").codigos == ("Q-SOLO-SCRIPT",)


def test_cada_funcion_qlik_emitida_figura_en_su_pagina_de_referencia() -> None:
    for nombre, slug in PAGINAS.items():
        pagina = (REFERENCIA / f"{slug}.md").read_text(encoding="utf-8")
        buscado = re.escape(nombre)
        assert re.search(rf"(?i)(?<![\w#]){buscado}(?![\w])", pagina), f"{nombre} no está en {slug}"
