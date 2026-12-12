"""Expresión de ControlIR a expresión Qlik: pasa por el mismo traductor que las de datos."""

from __future__ import annotations

from sgm.control import modelo as m
from sgm.qlik.expresiones import Traduccion, render

_OPS = {"AND": "and", "OR": "or"}


def a_texto_sas(e: m.Expr) -> str:
    """Texto SAS equivalente a una expresión de ControlIR (lo que entiende el analizador)."""
    if isinstance(e, m.Lit):
        if e.value is None:
            return "."
        if isinstance(e.value, str):
            return "'" + e.value.replace("'", "''") + "'"
        return str(e.value)
    if isinstance(e, m.Var):
        return f"&{e.name}"
    if isinstance(e, m.Call):
        return f"{e.fn}({', '.join(a_texto_sas(a) for a in e.args)})"
    if isinstance(e, m.Not):
        return f"(not {a_texto_sas(e.e)})"
    if isinstance(e, m.Bin):
        return f"({a_texto_sas(e.left)} {_OPS.get(e.op, e.op)} {a_texto_sas(e.right)})"
    raise TypeError(type(e).__name__)


def traducir(e: m.Expr) -> Traduccion:
    return render(a_texto_sas(e), "script")
