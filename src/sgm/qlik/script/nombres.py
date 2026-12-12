"""Nombres de tablas y campos del script Qlik.

SAS no distingue mayúsculas y Qlik sí: cada tabla y cada campo se escribe con la grafía de su
primera aparición en el SAS y todas las referencias se normalizan a ella (`Grafias`).
"""

from __future__ import annotations

import re

_VERSION = re.compile(r"@v(\d+)$")
_REF = re.compile(r"&([A-Za-z_]\w*)\.?")


class Grafias:
    """Registro de grafías: la primera forma vista de un nombre gana."""

    def __init__(self) -> None:
        self._vistas: dict[str, str] = {}

    def __call__(self, nombre: str) -> str:
        return self._vistas.setdefault(nombre.casefold(), nombre)


def tabla_de_dataset(dataset: str) -> str:
    """`WORK.t` -> `t`; `LIB.t` -> `LIB.t`; `WORK.t@v2` -> `t__v2`. Sin corchetes."""
    base, version = dataset, ""
    if m := _VERSION.search(dataset):
        base, version = dataset[: m.start()], f"__v{m.group(1)}"
    base = _REF.sub(lambda m: f"$({m.group(1)})", base)
    partes = base.split(".")
    if len(partes) > 1 and partes[0].upper() == "WORK":
        partes = partes[1:]
    return ".".join(partes) + version


def entre_corchetes(nombre: str) -> str:
    return f"[{nombre}]"


def literal(texto: str) -> str:
    """Literal de texto de Qlik: comillas simples, la comilla se duplica."""
    return "'" + texto.replace("'", "''") + "'"
