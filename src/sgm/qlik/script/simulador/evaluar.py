"""Evaluación de expresiones Qlik: valores, NULL y booleanos.

Referencias: `null-value-handling.md` (NULL, celdas vacías y comparaciones) y `null-functions.md`
(IsNull devuelve -1 o 0). Un booleano es -1 (verdadero), 0 (falso) o NULL. La comparación es
numérica cuando ambos lados son números, porque las celdas de CSV son texto. Lo que no tiene
página verificada (concatenar con NULL, aritmética con texto no numérico, división por cero)
lanza `SimuladorNoSoporta`.
"""

from __future__ import annotations

import operator
from collections.abc import Callable
from decimal import Decimal

from .errores import SimuladorNoSoporta
from .estado import Estado
from .funciones import llamar
from .tablas import booleano, formatear, numero, verdad

Ambito = dict[str, int]
_COMPARACION: dict[str, Callable[[object, object], bool]] = {
    "=": operator.eq,
    "<>": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


def evaluar(nodo: tuple, ambito: Ambito | None, fila: tuple | None, estado: Estado) -> object:
    """Valor de `nodo`. `ambito` y `fila` son None fuera de una tabla (LET, $(=…))."""
    tipo = nodo[0]
    if tipo == "lit":
        return nodo[1]
    if tipo == "campo":
        return _campo(nodo[1], ambito, fila)
    if tipo == "neg":
        return _negar(evaluar(nodo[1], ambito, fila, estado))
    if tipo == "no":
        valor = verdad(evaluar(nodo[1], ambito, fila, estado))
        return None if valor is None else booleano(not valor)
    if tipo == "op":
        izquierda = evaluar(nodo[2], ambito, fila, estado)
        derecha = evaluar(nodo[3], ambito, fila, estado)
        return _operar(nodo[1], izquierda, derecha)
    if tipo == "llamada":
        args = tuple(evaluar(arg, ambito, fila, estado) for arg in nodo[2])
        return llamar(nodo[1], args, estado)
    raise SimuladorNoSoporta(f"nodo de expresión desconocido: {tipo}")


def _campo(nombre: str, ambito: Ambito | None, fila: tuple | None) -> object:
    if ambito is None or fila is None:
        raise SimuladorNoSoporta(f"campo [{nombre}] fuera de una tabla")
    indice = ambito.get(nombre.lower())
    if indice is None:
        raise SimuladorNoSoporta(f"campo [{nombre}] no existe en la tabla")
    return fila[indice]


def _operar(op: str, izquierda: object, derecha: object) -> object:
    if op == "or":
        return _o(izquierda, derecha)
    if op == "and":
        return _y(izquierda, derecha)
    if op == "&":
        return _concatenar(izquierda, derecha)
    if op in _COMPARACION:
        return _comparar(op, izquierda, derecha)
    return _aritmetica(op, izquierda, derecha)


def _y(izquierda: object, derecha: object) -> Decimal | None:
    va, vb = verdad(izquierda), verdad(derecha)
    if va is False or vb is False:
        return booleano(False)
    if va is None or vb is None:
        return None
    return booleano(True)


def _o(izquierda: object, derecha: object) -> Decimal | None:
    va, vb = verdad(izquierda), verdad(derecha)
    if va is True or vb is True:
        return booleano(True)
    if va is None or vb is None:
        return None
    return booleano(False)


def _concatenar(izquierda: object, derecha: object) -> str:
    if izquierda is None or derecha is None:
        raise SimuladorNoSoporta("'&' con NULL: sin página verificada")
    return f"{formatear(izquierda)}{formatear(derecha)}"


def _comparar(op: str, izquierda: object, derecha: object) -> Decimal | None:
    if izquierda is None or derecha is None:
        return None
    na, nb = numero(izquierda), numero(derecha)
    if na is not None and nb is not None:
        resultado = _COMPARACION[op](na, nb)
    else:
        resultado = _COMPARACION[op](formatear(izquierda), formatear(derecha))
    return booleano(bool(resultado))


def _aritmetica(op: str, izquierda: object, derecha: object) -> Decimal | None:
    if izquierda is None or derecha is None:
        return None
    na, nb = numero(izquierda), numero(derecha)
    if na is None or nb is None:
        raise SimuladorNoSoporta(f"operador {op!r} con valor no numérico")
    if op == "+":
        return na + nb
    if op == "-":
        return na - nb
    if op == "*":
        return na * nb
    if nb == 0:
        raise SimuladorNoSoporta("división por cero: sin página verificada")
    return na / nb


def _negar(valor: object) -> Decimal | None:
    if valor is None:
        return None
    numeral = numero(valor)
    if numeral is None:
        raise SimuladorNoSoporta(f"negación de valor no numérico: {valor!r}")
    return -numeral
