"""Validaciones y adaptadores comunes de las funciones escalares del simulador.

Viven aquí para que `funciones.py` y los módulos `funciones_*.py` los compartan sin depender del
módulo de despacho (evita ciclos de importación). Lanzan `SimuladorNoSoporta` cuando el argumento
no tiene un significado que el simulador pueda sostener, en lugar de inventar un resultado.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from .errores import SimuladorNoSoporta
from .estado import Estado
from .tablas import formatear, numero

Funcion = Callable[[tuple[Any, ...], Estado], object]


def aridad(nombre: str, args: tuple[Any, ...], minimo: int, maximo: int) -> None:
    if not minimo <= len(args) <= maximo:
        raise SimuladorNoSoporta(
            f"{nombre}() con {len(args)} argumentos; se esperan {minimo}-{maximo}"
        )


def num(nombre: str, valor: object) -> Decimal:
    numeral = numero(valor)
    if numeral is None:
        raise SimuladorNoSoporta(f"{nombre}() con valor no numérico: {valor!r}")
    return numeral


def entero(nombre: str, valor: object) -> int:
    return int(num(nombre, valor))


def texto_obligatorio(nombre: str, valor: object) -> str:
    texto = formatear(valor)
    if texto is None:
        raise SimuladorNoSoporta(f"{nombre}() con NULL donde se espera un texto")
    return texto


def texto_unario(nombre: str, funcion: Callable[[str], object]) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 1)
        texto = formatear(args[0])
        return None if texto is None else funcion(texto)

    return aplicar


def numerico_unario(nombre: str, funcion: Callable[[Decimal], Decimal]) -> Funcion:
    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 1)
        return None if args[0] is None else funcion(num(nombre, args[0]))

    return aplicar
