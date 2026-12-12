"""Funciones de fecha del simulador: MakeDate, Year, Month, Day, MonthStart, MonthEnd y AddMonths.

Referencias: `date-time-functions.md` (una fecha es un número serial: días desde el 30-dic-1899,
la parte fraccionaria es la hora), `makedate.md`, `year.md` (entero), `month.md` (Qlik devuelve
un valor dual: nombre «Oct» y número 1-12; el simulador devuelve el número), `day.md`,
`monthstart.md` / `monthend.md` (primer y último día del mes) y `addmonths.md`.

Supuestos no confirmados en las páginas consultadas: AddMonths conserva el día del mes y lo ajusta
al último día del mes de destino si no existe, y solo admite dos argumentos (el modo no se
modela); MakeDate con una fecha inexistente lanza en lugar de devolver NULL.
"""

from __future__ import annotations

import calendar
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from .ayudas import Funcion, aridad, entero
from .errores import SimuladorNoSoporta
from .estado import Estado

_EPOCA = date(1899, 12, 30)


def _serial(dia: date) -> Decimal:
    return Decimal((dia - _EPOCA).days)


def _fecha(nombre: str, valor: object) -> date:
    try:
        return _EPOCA + timedelta(days=entero(nombre, valor))
    except OverflowError as error:
        raise SimuladorNoSoporta(f"{nombre}() con fecha fuera de rango") from error


def _makedate(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("makedate", args, 3, 3)
    if any(valor is None for valor in args):
        return None
    anio, mes, dia = (entero("makedate", valor) for valor in args)
    try:
        return _serial(date(anio, mes, dia))
    except ValueError as error:
        raise SimuladorNoSoporta(f"makedate({anio}, {mes}, {dia}): fecha inválida") from error


def _componente(nombre: str, extraer: Callable[[date], int]) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 1)
        if args[0] is None:
            return None
        return Decimal(extraer(_fecha(nombre, args[0])))

    return aplicar


def _desplazar_meses(dia: date, meses: int) -> tuple[int, int]:
    """Devuelve (año, mes) de `dia` desplazado `meses` meses; `mes` va de 1 a 12."""
    anio, mes = divmod(dia.year * 12 + (dia.month - 1) + meses, 12)
    return anio, mes + 1


def _extremo_de_mes(nombre: str, primero: bool) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 2)
        if any(valor is None for valor in args):
            return None
        meses = entero(nombre, args[1]) if len(args) == 2 else 0
        anio, mes = _desplazar_meses(_fecha(nombre, args[0]), meses)
        if primero:
            return _serial(date(anio, mes, 1))
        return _serial(date(anio, mes, calendar.monthrange(anio, mes)[1]))

    return aplicar


def _addmonths(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("addmonths", args, 2, 2)
    if args[0] is None or args[1] is None:
        return None
    dia = _fecha("addmonths", args[0])
    anio, mes = _desplazar_meses(dia, entero("addmonths", args[1]))
    ultimo = calendar.monthrange(anio, mes)[1]
    return _serial(date(anio, mes, min(dia.day, ultimo)))


FUNCIONES_FECHA: dict[str, Funcion] = {
    "makedate": _makedate,
    "year": _componente("year", lambda dia: dia.year),
    "month": _componente("month", lambda dia: dia.month),
    "day": _componente("day", lambda dia: dia.day),
    "monthstart": _extremo_de_mes("monthstart", primero=True),
    "monthend": _extremo_de_mes("monthend", primero=False),
    "addmonths": _addmonths,
}
