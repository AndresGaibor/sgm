"""Funciones de agregación de un LOAD con GROUP BY (Sum, Count, Min, Max, Avg).

Referencias: `basic-aggregation-functions.md` y `aggregation-functions.md`. Sum, Min, Max y Avg
ignoran NULL y cadenas vacías. Count(x) cuenta los valores no NULL. `Sum(1)` cuenta filas porque
el argumento vale 1 en cada fila.

Supuestos no confirmados en las páginas consultadas: Sum sobre un grupo sin valores vale 0;
Min, Max y Avg sobre un grupo sin valores valen NULL. Min y Max sobre texto solo se aceptan si
todos los valores son texto.
"""

from __future__ import annotations

from decimal import Decimal

from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import Ambito, evaluar
from .tablas import formatear, numero


def agregar(
    nombre: str,
    argumentos: tuple,
    filas: list[tuple],
    ambito: Ambito,
    estado: Estado,
) -> object:
    """Valor de la agregación `nombre` sobre las filas de un grupo."""
    if len(argumentos) != 1:
        raise SimuladorNoSoporta(f"{nombre}() requiere un argumento")
    valores = [evaluar(argumentos[0], ambito, fila, estado) for fila in filas]
    if nombre == "count":
        return Decimal(sum(1 for valor in valores if valor is not None))
    presentes = [valor for valor in valores if valor is not None and valor != ""]
    if nombre == "sum":
        return sum((_numero(nombre, valor) for valor in presentes), Decimal(0))
    if not presentes:
        return None
    if nombre == "avg":
        total = sum((_numero(nombre, valor) for valor in presentes), Decimal(0))
        return total / len(presentes)
    if nombre in ("min", "max"):
        return _extremo(nombre, presentes)
    raise SimuladorNoSoporta(f"agregación {nombre}() no soportada por el simulador")


def _numero(nombre: str, valor: object) -> Decimal:
    numeral = numero(valor)
    if numeral is None:
        raise SimuladorNoSoporta(f"{nombre}() con valor no numérico: {valor!r}")
    return numeral


def _extremo(nombre: str, presentes: list) -> object:
    numeros = [numero(valor) for valor in presentes]
    elegir = min if nombre == "min" else max
    if all(valor is not None for valor in numeros):
        return elegir(numeros)
    if any(valor is not None for valor in numeros):
        raise SimuladorNoSoporta(f"{nombre}() mezcla números y texto")
    return elegir(formatear(valor) for valor in presentes)
