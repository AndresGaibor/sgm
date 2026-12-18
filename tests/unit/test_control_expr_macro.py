"""Expresiones de macro a ControlIR."""

from __future__ import annotations

from sgm.control.expr_macro import parse_macro_expr
from sgm.control.modelo import Call, Lit, Not, Var
from sgm.ir.models import Evidence

EV = Evidence("p.sas", 1, 1, "archivo")


def _forma(expr) -> object:
    if isinstance(expr, Lit):
        return expr.value
    if isinstance(expr, Var):
        return ("var", expr.name)
    if isinstance(expr, Call):
        return (expr.fn, *[_forma(a) for a in expr.args])
    if isinstance(expr, Not):
        return ("not", _forma(expr.e))
    return (expr.op, _forma(expr.left), _forma(expr.right))


def _ok(texto: str) -> object:
    expr, pendiente = parse_macro_expr(texto, EV)
    assert pendiente is None
    return _forma(expr)


def test_comparacion_con_variable() -> None:
    assert _ok("&x = 1") == ("=", ("var", "x"), 1)
    assert _ok("&Anio. ne 2020") == ("<>", ("var", "anio"), 2020)


def test_logica_y_precedencia() -> None:
    assert _ok("&a > 1 and &b < 2 or not &c = 3") == (
        "OR",
        ("AND", (">", ("var", "a"), 1), ("<", ("var", "b"), 2)),
        ("not", ("=", ("var", "c"), 3)),
    )


def test_in_se_expande_a_igualdades() -> None:
    assert _ok("&m in (1 2)") == (
        "OR", ("=", ("var", "m"), 1), ("=", ("var", "m"), 2)
    )


def test_sysfunc_y_envoltorios() -> None:
    assert _ok("%sysfunc(exist(work.t)) = 0") == ("=", ("exist", "work.t"), 0)
    assert _ok("%eval(&n + 1) > %str(3)") == (">", ("+", ("var", "n"), 1), 3)
    assert _ok("%sysfunc(today())") == ("today",)


def test_cadena_entre_comillas() -> None:
    assert _ok("&tipo = 'A'") == ("=", ("var", "tipo"), "A")


def test_lo_que_no_se_entiende_da_literal_y_pendiente() -> None:
    expr, pendiente = parse_macro_expr("&&v&i = 1", EV)

    assert isinstance(expr, Lit) and expr.value == "&&v&i = 1"
    assert pendiente is not None and pendiente.codigo == "P-MACRO-EXPR"


def test_funcion_de_macro_sobre_parametro_vacio_da_texto_vacio() -> None:
    assert _ok("%trim(%lowcase())") == ("trim", ("lowcase", ""))


def test_comparacion_contra_texto_nulo_al_final_de_la_condicion() -> None:
    assert _ok("%scan(&x, 1, '|') ne") == ("<>", ("scan", ("var", "x"), 1, "|"), "")
    assert _ok("%qscan(&x, 1) eq") == ("=", ("scan", ("var", "x"), 1), "")


def test_sysfunc_con_formato_y_sysevalf_con_conversion() -> None:
    assert _ok("%sysfunc(today(), yymmdd10.)") == ("put", ("today",), "yymmdd10.")
    assert _ok("%sysevalf(&a/&b, ceil)") == ("ceil", ("/", ("var", "a"), ("var", "b")))
    assert _ok("%superq(nombre)") == ("var", "nombre")
    expr, pendiente = parse_macro_expr("%sysevalf(&a, boolean)", EV)
    assert pendiente is not None
    _, pendiente = parse_macro_expr("%sysfunc(today(), yymmdd10., x)", EV)
    assert pendiente is not None
