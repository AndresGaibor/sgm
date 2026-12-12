"""Construye el árbol ControlIR a partir de la lista plana de pasos del programa.

Cada `ProgramItem` trae `control`: la ruta de bloques dinámicos (`%if`, `%do`) que lo rodean, y
`lower_items` deja en `Builder.ops_por_item` los operadores que creó para cada uno. Los pasos que
comparten el mismo bloque se agrupan en un `Si`, `Repetir` o `RepetirMientras`.
Los ids de `PasoDatos` son los del grafo recién construido: las pasadas posteriores pueden
fusionar operadores, así que un destino debe resolverlos con `Operator.origin` y la evidencia.
"""

from __future__ import annotations

from collections.abc import Sequence

from sgm.control.expr_macro import parse_macro_expr
from sgm.control.lift_pasos import hoja
from sgm.control.modelo import (
    Bloque,
    Expr,
    Nodo,
    PasoDatos,
    Repetir,
    RepetirMientras,
    Si,
)
from sgm.frontend.macros_modelo import ControlFrame
from sgm.ir.models import Evidence, Operator

_Entrada = tuple[object, list[Operator], tuple[ControlFrame, ...]]


def _evidencia(item) -> Evidence:
    paso = item.item
    inicio = getattr(paso, "line", item.line)
    return Evidence(item.file, inicio, getattr(paso, "end_line", inicio), item.label, item.call)


def _expr(texto: str, ev: Evidence, pendientes: list[Nodo]) -> Expr:
    expr, pendiente = parse_macro_expr(texto, ev)
    if pendiente is not None:
        pendientes.append(pendiente)
    return expr


def _evidencia_grupo(entradas: Sequence[_Entrada]) -> Evidence:
    primera, ultima = _evidencia(entradas[0][0]), _evidencia(entradas[-1][0])
    return Evidence(primera.file, primera.line_start, ultima.line_end, primera.label)


def _bloque(entradas: Sequence[_Entrada], ev: Evidence) -> Bloque:
    return Bloque(tuple(_cuerpo(entradas)), ev)


def _grupo(cabeza: ControlFrame, entradas: list[_Entrada]) -> list[Nodo]:
    ev = _evidencia_grupo(entradas)
    pendientes: list[Nodo] = []
    resto = [(i, o, c[1:]) for i, o, c in entradas]
    if cabeza.kind == "si":
        cond = _expr(cabeza.datos[0], ev, pendientes)
        then = [r for r, e in zip(resto, entradas, strict=True) if e[2][0].rama == "then"]
        sino = [r for r, e in zip(resto, entradas, strict=True) if e[2][0].rama == "else"]
        nodo = Si(cond, _bloque(then, ev), _bloque(sino, ev) if sino else None, ev)
    elif cabeza.datos[0] in {"while", "until"}:
        cond = _expr(cabeza.datos[1], ev, pendientes)
        nodo = RepetirMientras(cond, _bloque(resto, ev), cabeza.datos[0] == "until", ev)
    else:
        var, desde, hasta, paso = cabeza.datos
        nodo = Repetir(
            var, _expr(desde, ev, pendientes), _expr(hasta, ev, pendientes),
            _expr(paso, ev, pendientes), _bloque(resto, ev), ev,
        )
    return [*pendientes, nodo]


def _cuerpo(entradas: Sequence[_Entrada]) -> list[Nodo]:
    nodos: list[Nodo] = []
    ultimo = ""
    i = 0
    while i < len(entradas):
        item, operadores, ruta = entradas[i]
        if not ruta:
            nuevos = hoja(item.item, operadores, _evidencia(item), ultimo)
            for nodo in nuevos:
                if isinstance(nodo, PasoDatos) and nodo.operadores:
                    ultimo = nodo.operadores[-1]
            nodos.extend(nuevos)
            i += 1
            continue
        clave = (ruta[0].kind, ruta[0].ident)
        j = i
        while j < len(entradas) and entradas[j][2] and (
            entradas[j][2][0].kind, entradas[j][2][0].ident
        ) == clave:
            j += 1
        nodos.extend(_grupo(ruta[0], list(entradas[i:j])))
        i = j
    return nodos


def construir(items: Sequence, ops_por_item: dict[int, list[Operator]], ev: Evidence) -> Bloque:
    """Árbol de control del programa. `items` son los `ProgramItem` en orden de lowering."""
    entradas = [
        (item, ops_por_item.get(i, []), tuple(item.control)) for i, item in enumerate(items)
    ]
    return Bloque(tuple(_cuerpo(entradas)), ev)
