"""Tablas y valores del simulador: texto, números y NULL.

Un CSV de origen no tiene NULL: una celda vacía es texto vacío (`null-value-handling.md`). Los
booleanos de Qlik son -1 (verdadero), 0 (falso) y NULL.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from .errores import SimuladorNoSoporta

_NUMERO = re.compile(r"-?\d+(\.\d+)?")
VERDADERO = Decimal(-1)
FALSO = Decimal(0)


@dataclass
class Tabla:
    """Tabla con columnas en orden de carga. Los valores son texto o None (NULL)."""

    columnas: tuple[str, ...]
    filas: list[tuple[str | None, ...]] = field(default_factory=list)


def numero(valor: object) -> Decimal | None:
    """Número del valor, o None si es NULL, texto no numérico o cadena vacía."""
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, str) and _NUMERO.fullmatch(valor):
        return Decimal(valor)
    return None


def booleano(valor: bool) -> Decimal:
    """Representación de Qlik para verdadero (-1) y falso (0)."""
    return VERDADERO if valor else FALSO


def verdad(valor: object) -> bool | None:
    """Valor booleano de una expresión: NULL se queda en None; un texto no numérico no es válido."""
    if valor is None:
        return None
    numeral = numero(valor)
    if numeral is None:
        raise SimuladorNoSoporta(f"valor no booleano: {valor!r}")
    return numeral != 0


def formatear(valor: object) -> str | None:
    """Texto de un valor. NULL se queda en None; un entero no lleva decimales."""
    if valor is None:
        return None
    if isinstance(valor, Decimal):
        if valor == valor.to_integral_value():
            return str(int(valor))
        return format(valor.normalize(), "f")
    return str(valor)


def leer_csv(ruta: Path, delimitador: str) -> Tabla:
    """Lee un CSV con encabezado. Las filas vacías se omiten; las celdas vacías son texto ''."""
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.reader(archivo, delimiter=delimitador)
        try:
            columnas = tuple(next(lector))
        except StopIteration:
            raise SimuladorNoSoporta(f"CSV sin encabezado: {ruta.name}") from None
        filas: list[tuple[str | None, ...]] = []
        for numero_fila, fila in enumerate(lector, start=2):
            if not fila:
                continue
            if len(fila) != len(columnas):
                raise SimuladorNoSoporta(f"{ruta.name}: fila {numero_fila} con {len(fila)} campos")
            filas.append(tuple(fila))
    return Tabla(columnas, filas)


def escribir_csv(ruta: Path, tabla: Tabla, delimitador: str) -> None:
    """Escribe la tabla como CSV con encabezado; NULL se escribe como celda vacía."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=delimitador, lineterminator="\n")
        escritor.writerow(tabla.columnas)
        for fila in tabla.filas:
            escritor.writerow(["" if valor is None else valor for valor in fila])
