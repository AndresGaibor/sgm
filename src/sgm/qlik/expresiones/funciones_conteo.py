"""Funciones SAS de conteo, rango y calendario con equivalente Qlik acotado.

Cada regla cita su página SAS (`lefunctionsref`) y su página Qlik (`docs/referencia/qlik/`);
lo que no se puede demostrar lanza `Pendiente`. `funciones._llamar` las consulta después de las
especiales.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from sgm.qlik.expresiones import arbol as a
from sgm.qlik.expresiones.funciones import Pendiente

if TYPE_CHECKING:
    from sgm.qlik.expresiones.render import Traductor


def _count(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) != 2:
        raise Pendiente("Q-ARIDAD", f"COUNT con {len(args)} argumento(s)")
    t.parcial("Q-COUNT-SEMANTICA", "COUNT de SAS y SubStringCount no están comparados con "
              "solapes ni modificadores")
    return t.fn("SubStringCount", t.e(args[0]), t.e(args[1]))


def _n(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if not args:
        raise Pendiente("Q-ARIDAD", "N sin argumentos")
    return t.fn("RangeNumericCount", *[t.e(x) for x in args])


def _nmiss(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if not args:
        raise Pendiente("Q-ARIDAD", "NMISS sin argumentos")
    t.parcial("Q-NMISS-TEXTO", "RangeMissingCount también cuenta textos")
    return t.fn("RangeMissingCount", *[t.e(x) for x in args])


def _lengthc(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) != 1:
        raise Pendiente("Q-ARIDAD", f"LENGTHC con {len(args)} argumento(s)")
    t.parcial("Q-LENGTHC-BLANCOS", "LENGTHC cuenta los blancos finales; depende de que Qlik "
              "los conserve")
    return t.fn("Len", t.e(args[0]))


def _intck(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    """INTCK cuenta fronteras de intervalo (método DISCRETE por omisión)."""
    if len(args) != 3 or not isinstance(args[0], a.Cad):
        raise Pendiente("Q-INTCK-INTERVALO", "INTCK con intervalo no literal o con método")
    intervalo = args[0].valor.strip().lower()
    inicio, fin = t.e(args[1]), t.e(args[2])
    if intervalo == "month":
        meses_fin = f"{t.fn('Year', fin)}*12+{t.fn('Month', fin)}"
        meses_inicio = f"{t.fn('Year', inicio)}*12+{t.fn('Month', inicio)}"
        return f"(({meses_fin})-({meses_inicio}))"
    if intervalo == "year":
        return f"({t.fn('Year', fin)}-{t.fn('Year', inicio)})"
    if intervalo == "day":
        return f"({t.fn('Floor', fin)}-{t.fn('Floor', inicio)})"
    raise Pendiente("Q-INTCK-INTERVALO", f"INTCK('{intervalo}', …) sin equivalencia")


def _time(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if args:
        raise Pendiente("Q-ARIDAD", f"TIME con {len(args)} argumento(s)")
    t.parcial("Q-HORA-ACTUAL", "la hora es la del motor de recarga de Qlik")
    return t.fn("Round", f"{t.fn('Frac', t.fn('Now', '1'))}*86400")


CONTEO: dict[str, Callable] = {
    "count": _count, "n": _n, "nmiss": _nmiss, "lengthc": _lengthc, "intck": _intck,
    "time": _time,
}
