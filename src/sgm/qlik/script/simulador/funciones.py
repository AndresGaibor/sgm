"""Funciones escalares soportadas por el simulador.

Referencias: `string-functions.md` (Upper, Lower, Trim, Len, Left, Right, Mid), `null-functions.md`
(IsNull, Null), `coalesce.md`, `peek.md` (Peek) y `noofrows.md` (NoOfRows). Las funciones de
agregación (Sum, Count, Min, Max, Avg) se evalúan en `agregados.py`; aquí lanzan error si aparecen
fuera de un LOAD con agregación.

Supuestos no confirmados en las páginas consultadas: Len, Upper, Lower y las demás funciones de
texto devuelven NULL ante NULL; Round redondea la mitad hacia arriba; Floor y Abs operan sobre
números.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Any

from .errores import SimuladorNoSoporta
from .estado import Estado
from .tablas import Tabla, booleano, formatear, numero, verdad

AGREGADOS = frozenset({"sum", "count", "min", "max", "avg"})
Funcion = Callable[[tuple[Any, ...], Estado], object]


def llamar(nombre: str, args: tuple[Any, ...], estado: Estado) -> object:
    if nombre in AGREGADOS:
        raise SimuladorNoSoporta(f"{nombre}() solo es válida en un LOAD con agregación")
    funcion = _FUNCIONES.get(nombre)
    if funcion is None:
        raise SimuladorNoSoporta(f"función {nombre}() no soportada por el simulador")
    return funcion(args, estado)


def _aridad(nombre: str, args: tuple[Any, ...], minimo: int, maximo: int) -> None:
    if not minimo <= len(args) <= maximo:
        raise SimuladorNoSoporta(
            f"{nombre}() con {len(args)} argumentos; se esperan {minimo}-{maximo}"
        )


def _num(nombre: str, valor: object) -> Decimal:
    numeral = numero(valor)
    if numeral is None:
        raise SimuladorNoSoporta(f"{nombre}() con valor no numérico: {valor!r}")
    return numeral


def _entero(nombre: str, valor: object) -> int:
    return int(_num(nombre, valor))


def _texto_obligatorio(nombre: str, valor: object) -> str:
    texto = formatear(valor)
    if texto is None:
        raise SimuladorNoSoporta(f"{nombre}() con NULL donde se espera un nombre")
    return texto


def _texto_unario(nombre: str, funcion: Callable[[str], object]) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        _aridad(nombre, args, 1, 1)
        texto = formatear(args[0])
        return None if texto is None else funcion(texto)

    return aplicar


def _numerico_unario(nombre: str, funcion: Callable[[Decimal], Decimal]) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        _aridad(nombre, args, 1, 1)
        return None if args[0] is None else funcion(_num(nombre, args[0]))

    return aplicar


def _round(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("round", args, 1, 2)
    if args[0] is None:
        return None
    digitos = _entero("round", args[1]) if len(args) == 2 else 0
    return _num("round", args[0]).quantize(Decimal(1).scaleb(-digitos), rounding=ROUND_HALF_UP)


def _left(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("left", args, 2, 2)
    texto = formatear(args[0])
    return None if texto is None else texto[: max(_entero("left", args[1]), 0)]


def _right(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("right", args, 2, 2)
    texto = formatear(args[0])
    if texto is None:
        return None
    n = max(_entero("right", args[1]), 0)
    return texto[max(len(texto) - n, 0) :]


def _mid(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("mid", args, 2, 3)
    texto = formatear(args[0])
    if texto is None:
        return None
    inicio = _entero("mid", args[1])
    if inicio < 1:
        raise SimuladorNoSoporta("Mid() con posición menor que 1 (base 1)")
    if len(args) == 2:
        return texto[inicio - 1 :]
    return texto[inicio - 1 : inicio - 1 + max(_entero("mid", args[2]), 0)]


def _coalesce(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("coalesce", args, 1, 99)
    return next((valor for valor in args if valor is not None), None)


def _null(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("null", args, 0, 0)
    return None


def _isnull(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("isnull", args, 1, 1)
    return booleano(args[0] is None)


def _if(args: tuple[Any, ...], _estado: Estado) -> object:
    _aridad("if", args, 3, 3)
    return args[1] if verdad(args[0]) else args[2]


def _columna(tabla: Tabla, nombre: str) -> int:
    for indice, columna in enumerate(tabla.columnas):
        if columna.lower() == nombre.lower():
            return indice
    raise SimuladorNoSoporta(f"campo {nombre!r} no existe en la tabla {tabla.columnas}")


def _peek(args: tuple[Any, ...], estado: Estado) -> object:
    _aridad("peek", args, 2, 3)
    campo = _texto_obligatorio("peek", args[0])
    fila = Decimal(-1) if len(args) == 2 else args[1]
    tabla = estado.tabla(_texto_obligatorio("peek", args[-1]))
    columna = _columna(tabla, campo)
    filas = len(tabla.filas)
    indice = _entero("peek", fila)
    if indice < 0:
        indice += filas
    if not 0 <= indice < filas:
        return None
    return tabla.filas[indice][columna]


def _noofrows(args: tuple[Any, ...], estado: Estado) -> object:
    _aridad("noofrows", args, 1, 1)
    return Decimal(len(estado.tabla(_texto_obligatorio("noofrows", args[0])).filas))


_FUNCIONES: dict[str, Funcion] = {
    "upper": _texto_unario("upper", str.upper),
    "lower": _texto_unario("lower", str.lower),
    "trim": _texto_unario("trim", str.strip),
    "ltrim": _texto_unario("ltrim", str.lstrip),
    "rtrim": _texto_unario("rtrim", str.rstrip),
    "len": _texto_unario("len", lambda texto: Decimal(len(texto))),
    "round": _round,
    "floor": _numerico_unario("floor", lambda n: n.to_integral_value(rounding=ROUND_FLOOR)),
    "abs": _numerico_unario("abs", abs),
    "left": _left,
    "right": _right,
    "mid": _mid,
    "coalesce": _coalesce,
    "null": _null,
    "isnull": _isnull,
    "if": _if,
    "peek": _peek,
    "noofrows": _noofrows,
}
