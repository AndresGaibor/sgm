"""Familias de versiones de un mismo proyecto.

Los repositorios reales guardan copias con sufijo de versión (`_v2`, «versión anterior», `_aut`).
Migrar solo la última de cada familia evita traducir lo mismo varias veces. La clave de familia es
la ruta sin esos sufijos, en minúsculas y sin acentos; la última versión es la de `modified`
mayor (milisegundos del propio CPF) y, si empatan, la que no cuelga de una carpeta de versiones
anteriores.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from sgm.ingest.lote import Entry

_SUFIJO_VERSION = re.compile(r"(?i)(?:[_ -]?v\d+|versi\w*\s*anterior\w*|_aut)$")
_CARPETA_ANTERIOR = re.compile(r"(?i)versi\w*(?:\s+anterior\w*)?")
_MODIFIED = re.compile(r'"modified"\s*:\s*(\d+)')


@dataclass(frozen=True)
class Familia:
    clave: str
    ultima: Entry
    omitidas: tuple[Entry, ...]


def _simple(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto)
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", plano.lower()).strip("-")


def clave_familia(nombre: str) -> str:
    """Ruta sin sufijos de versión, normalizada; dos versiones del mismo proyecto la comparten."""
    partes = (_simple(_SUFIJO_VERSION.sub("", Path(p).stem)) for p in Path(nombre).parts)
    return "/".join(parte for parte in partes if parte)  # la carpeta «versión anterior» se pierde


def modificado(entrada: Entry) -> int | None:
    """`modified` de la raíz del CPF (ms), o None si el archivo no lo trae."""
    encontrado = _MODIFIED.search(entrada.read()[:4000])
    return int(encontrado.group(1)) if encontrado else None


def _orden(entrada: Entry, fecha: int | None) -> tuple[int, int, str]:
    """Mayor es mejor: fecha, ruta vigente (no bajo carpeta anterior) y nombre."""
    anterior = any(_CARPETA_ANTERIOR.fullmatch(p) for p in Path(entrada.name).parts[:-1])
    return (fecha if fecha is not None else -1, 0 if anterior else 1, entrada.name.casefold())


def agrupar(entradas: list[Entry]) -> list[Familia]:
    """Agrupa por familia; el resultado sale ordenado por el nombre de la última versión."""
    grupos: dict[str, list[tuple[tuple[int, int, str], Entry]]] = {}
    for entrada in entradas:
        grupos.setdefault(clave_familia(entrada.name), []).append(
            (_orden(entrada, modificado(entrada)), entrada)
        )
    familias = []
    for clave, miembros in grupos.items():
        miembros.sort(key=lambda m: m[0], reverse=True)
        familias.append(Familia(clave, miembros[0][1], tuple(m[1] for m in miembros[1:])))
    return sorted(familias, key=lambda f: f.ultima.name.casefold())
