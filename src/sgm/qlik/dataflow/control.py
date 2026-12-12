"""Qué operadores un DataFlow no puede expresar: control dinámico y referencias a macro.

DataFlow no tiene variables, condiciones ni bucles. Los pasos de datos que viven dentro de un
`Si`, `Repetir` o `RepetirMientras` del `ControlIR`, o cuyo texto depende de una macrovariable
que sobrevive (`params["macro_refs"]`), se dejan fuera con el código `QDF-REQUIERE-SCRIPT`:
la salida es el destino `qlik-mixto` o `qlik-script`.
"""

from __future__ import annotations

from sgm.control.modelo import Bloque, PasoDatos, Repetir, RepetirMientras, Si
from sgm.ir.models import Plan

CODIGO = "QDF-REQUIERE-SCRIPT"


def _recoger(nodo: object, dentro: bool, salida: set[str]) -> None:
    if isinstance(nodo, Bloque):
        for hijo in nodo.cuerpo:
            _recoger(hijo, dentro, salida)
    elif isinstance(nodo, Si):
        _recoger(nodo.entonces, True, salida)
        if nodo.sino is not None:
            _recoger(nodo.sino, True, salida)
    elif isinstance(nodo, (Repetir, RepetirMientras)):
        _recoger(nodo.cuerpo, True, salida)
    elif isinstance(nodo, PasoDatos) and dentro:
        salida.update(nodo.operadores)


def operadores_que_requieren_script(plan: Plan) -> set[str]:
    """Ids de operadores bajo control dinámico o con referencias de macro sin resolver."""
    ids: set[str] = set()
    if plan.control is not None:
        _recoger(plan.control, False, ids)
    for operador in plan.graph.operators():
        if operador.params.get("macro_refs"):
            ids.add(operador.id)
    return ids
