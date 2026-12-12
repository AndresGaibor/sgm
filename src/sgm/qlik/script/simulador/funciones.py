"""Funciones escalares soportadas por el simulador.

Referencias: `string-functions.md` (Upper, Lower, Trim, Len, Left, Right, Mid), `null-functions.md`
(IsNull, Null), `coalesce.md`, `peek.md` (Peek) y `noofrows.md` (NoOfRows). Las funciones de
agregación (Sum, Count, Min, Max, Avg) se evalúan en `agregados.py`; aquí lanzan error si aparecen
fuera de un LOAD con agregación.

Supuestos no confirmados en las páginas consultadas: Len, Upper, Lower y las demás funciones de
texto devuelven NULL ante NULL; Abs opera sobre números. Las funciones de texto, numéricas, de
fecha y de rango viven en `funciones_*.py`.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .ayudas import (
    Funcion,
    aridad,
    entero,
    numerico_unario,
    texto_obligatorio,
    texto_unario,
)
from .errores import SimuladorNoSoporta
from .estado import Estado
from .funciones_fecha import FUNCIONES_FECHA
from .funciones_numero import FUNCIONES_NUMERO
from .funciones_rango import FUNCIONES_RANGO
from .funciones_texto import FUNCIONES_TEXTO
from .tablas import Tabla, booleano, formatear, verdad

AGREGADOS = frozenset({"sum", "count", "min", "max", "avg"})


def llamar(nombre: str, args: tuple[Any, ...], estado: Estado) -> object:
    if nombre in AGREGADOS:
        raise SimuladorNoSoporta(f"{nombre}() solo es válida en un LOAD con agregación")
    funcion = _FUNCIONES.get(nombre)
    if funcion is None:
        raise SimuladorNoSoporta(f"función {nombre}() no soportada por el simulador")
    return funcion(args, estado)


def _left(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("left", args, 2, 2)
    texto = formatear(args[0])
    return None if texto is None else texto[: max(entero("left", args[1]), 0)]


def _right(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("right", args, 2, 2)
    texto = formatear(args[0])
    if texto is None:
        return None
    n = max(entero("right", args[1]), 0)
    return texto[max(len(texto) - n, 0) :]


def _mid(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("mid", args, 2, 3)
    texto = formatear(args[0])
    if texto is None:
        return None
    inicio = entero("mid", args[1])
    if inicio < 1:
        raise SimuladorNoSoporta("Mid() con posición menor que 1 (base 1)")
    if len(args) == 2:
        return texto[inicio - 1 :]
    return texto[inicio - 1 : inicio - 1 + max(entero("mid", args[2]), 0)]


def _coalesce(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("coalesce", args, 1, 99)
    return next((valor for valor in args if valor is not None), None)


def _null(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("null", args, 0, 0)
    return None


def _isnull(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("isnull", args, 1, 1)
    return booleano(args[0] is None)


def _if(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("if", args, 3, 3)
    return args[1] if verdad(args[0]) else args[2]


def _columna(tabla: Tabla, nombre: str) -> int:
    for indice, columna in enumerate(tabla.columnas):
        if columna.lower() == nombre.lower():
            return indice
    raise SimuladorNoSoporta(f"campo {nombre!r} no existe en la tabla {tabla.columnas}")


def _peek(args: tuple[Any, ...], estado: Estado) -> object:
    aridad("peek", args, 2, 3)
    campo = texto_obligatorio("peek", args[0])
    fila = Decimal(-1) if len(args) == 2 else args[1]
    tabla = estado.tabla(texto_obligatorio("peek", args[-1]))
    columna = _columna(tabla, campo)
    filas = len(tabla.filas)
    indice = entero("peek", fila)
    if indice < 0:
        indice += filas
    if not 0 <= indice < filas:
        return None
    return tabla.filas[indice][columna]


def _noofrows(args: tuple[Any, ...], estado: Estado) -> object:
    aridad("noofrows", args, 1, 1)
    return Decimal(len(estado.tabla(texto_obligatorio("noofrows", args[0])).filas))


_FUNCIONES: dict[str, Funcion] = {
    **FUNCIONES_TEXTO,
    **FUNCIONES_NUMERO,
    **FUNCIONES_FECHA,
    **FUNCIONES_RANGO,
    "upper": texto_unario("upper", str.upper),
    "lower": texto_unario("lower", str.lower),
    "trim": texto_unario("trim", str.strip),
    "ltrim": texto_unario("ltrim", str.lstrip),
    "rtrim": texto_unario("rtrim", str.rstrip),
    "len": texto_unario("len", lambda texto: Decimal(len(texto))),
    "abs": numerico_unario("abs", abs),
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
