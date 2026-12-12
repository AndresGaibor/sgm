"""Referencias a macrovariables que sobreviven a la expansión.

Una referencia `&nombre` o `&nombre.` que el expansor no pudo resolver se protege como el
identificador `SGMV_<NOMBRE>__` para que un analizador de SQL o de expresiones la trate como
un nombre más. `restore` hace el camino inverso. Las comillas simples quedan literales, como en
SAS (mcrolref: resolución de `&` en comillas dobles). `refs_en` cuenta también las simples: dentro de
`execute (...)` SAS sustituye antes de mandar el texto al motor.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any

_PREFIJO = "SGMV_"
_SUFIJO = "__"
_REF = re.compile(r"&([A-Za-z_]\w*)\.?")
_PROTEGIDA = re.compile(rf"{_PREFIJO}([A-Za-z0-9_]+?){_SUFIJO}")
_SIMPLE = re.compile(r"'(?:[^']|'')*'")


def _proteger(texto: str, nombres: dict[str, str]) -> str:
    def sustituir(m: re.Match[str]) -> str:
        nombre = m.group(1)
        protegida = f"{_PREFIJO}{nombre.upper()}{_SUFIJO}"
        nombres[protegida] = nombre
        return protegida

    return _REF.sub(sustituir, texto)


def protect(text: str) -> tuple[str, dict[str, str]]:
    """Protege cada `&nombre`; devuelve el texto y el mapa `SGMV_X__` -> nombre original."""
    nombres: dict[str, str] = {}
    salida: list[str] = []
    fin = 0
    for m in _SIMPLE.finditer(text):
        salida.append(_proteger(text[fin : m.start()], nombres))
        salida.append(m.group(0))
        fin = m.end()
    salida.append(_proteger(text[fin:], nombres))
    return "".join(salida), nombres


def restore(text: str, render: Callable[[str], str]) -> str:
    """Sustituye cada `SGMV_X__` por `render(nombre)`; `nombre` va en minúsculas."""
    return _PROTEGIDA.sub(lambda m: render(m.group(1).lower()), text)


def refs_en(valor: Any) -> set[str]:
    """Nombres de macrovariables (minúsculas) con `&x` o `SGMV_X__` dentro de un valor anidado."""
    if isinstance(valor, str):
        directas = {m.group(1).lower() for m in _REF.finditer(valor)}
        return directas | {m.group(1).lower() for m in _PROTEGIDA.finditer(valor)}
    if isinstance(valor, dict):
        return set().union(*(refs_en(v) for v in valor.values())) if valor else set()
    if isinstance(valor, Iterable):
        return set().union(*(refs_en(v) for v in valor)) if valor else set()
    return set()
