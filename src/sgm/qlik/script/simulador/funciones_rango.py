"""Funciones de rango del simulador: RangeSum, RangeAvg, RangeMin y RangeMax.

Operan sobre los argumentos de un mismo registro (horizontal), no sobre filas. Referencias:
`rangesum.md` («treats all non-numeric values as 0») y `range-functions.md` (RangeMin, RangeMax y
RangeAvg devuelven el valor numérico menor, mayor o medio).

Supuesto no confirmado en las páginas consultadas: RangeMin, RangeMax y RangeAvg ignoran los
valores no numéricos y NULL; si no queda ningún número devuelven NULL.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from .ayudas import Funcion, aridad
from .estado import Estado
from .tablas import numero


def _numeros(args: tuple[Any, ...]) -> list[Decimal]:
    return [valor for valor in (numero(arg) for arg in args) if valor is not None]


def _rango_sobre_numeros(
    nombre: str, resumir: Callable[[list[Decimal]], Decimal]
) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 99)
        valores = _numeros(args)
        return resumir(valores) if valores else None

    return aplicar


def _suma_rango(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("rangesum", args, 1, 99)
    return sum((numero(arg) or Decimal(0) for arg in args), Decimal(0))


FUNCIONES_RANGO: dict[str, Funcion] = {
    "rangesum": _suma_rango,
    "rangeavg": _rango_sobre_numeros("rangeavg", lambda v: sum(v, Decimal(0)) / len(v)),
    "rangemin": _rango_sobre_numeros("rangemin", min),
    "rangemax": _rango_sobre_numeros("rangemax", max),
}
