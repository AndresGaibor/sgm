"""`%let` cuyo valor mezcla texto, referencias `&x.` y funciones de macro (`%substr(...)`).

SAS expande la plantilla en una sola cadena. Aquí cada llamada se traduce con el mismo analizador
de expresiones de macro y el resultado es la concatenación `texto || llamada || texto`, que
`render` pasa a una expresión de Qlik (`&`). Si una llamada no se entiende, no se adivina: se
devuelve `None` y el `%let` queda pendiente (`P-MACRO-EXPR`). Fuente SAS: `mcrolref`, «Macro
Functions».
"""

from __future__ import annotations

import re

from sgm.control.expr_macro import parse_macro_expr
from sgm.ir.models import Evidence
from sgm.qlik.expresiones import Traduccion, render
from sgm.qlik.script.control_expr import a_texto_sas

_NOMBRE = re.compile(r"%[A-Za-z_]\w*")


def _cierre(texto: str, abre: int) -> int | None:
    """Posición del `)` que cierra el `(` de `abre`, fuera de comillas; `None` si no cierra."""
    nivel, comilla = 0, ""
    for i in range(abre, len(texto)):
        c = texto[i]
        if comilla:
            if c == comilla:
                comilla = ""
        elif c in "'\"":
            comilla = c
        elif c == "(":
            nivel += 1
        elif c == ")":
            nivel -= 1
            if nivel == 0:
                return i
    return None


def _segmentos(texto: str) -> list[tuple[bool, str]] | None:
    """Literales y llamadas `%nombre(...)` de nivel superior; `None` si hay una llamada sin
    paréntesis o sin cerrar (no se sabe dónde termina)."""
    segmentos: list[tuple[bool, str]] = []
    pos = inicio = 0
    while pos < len(texto):
        m = _NOMBRE.match(texto, pos) if texto[pos] == "%" else None
        if m is None:
            pos += 1
            continue
        if m.end() >= len(texto) or texto[m.end()] != "(":
            return None
        fin = _cierre(texto, m.end())
        if fin is None:
            return None
        if pos > inicio:
            segmentos.append((False, texto[inicio:pos]))
        segmentos.append((True, texto[pos : fin + 1]))
        pos = inicio = fin + 1
    if inicio < len(texto):
        segmentos.append((False, texto[inicio:]))
    return segmentos


def traducir_plantilla_macro(texto: str | None, ev: Evidence) -> Traduccion | None:
    """Expresión Qlik de una plantilla con funciones de macro, o `None` si no se entiende."""
    if texto is None:
        return None
    segmentos = _segmentos(texto)
    if not segmentos or not any(llamada for llamada, _ in segmentos):
        return None
    partes: list[str] = []
    for llamada, trozo in segmentos:
        if llamada:
            expr, pendiente = parse_macro_expr(trozo, ev)
            if pendiente is not None:
                return None
            partes.append(a_texto_sas(expr))
        else:
            partes.append('"' + trozo.replace('"', '""') + '"')
    res = render(" || ".join(partes), "script")
    return res if res.texto is not None else None
