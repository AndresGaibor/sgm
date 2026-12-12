"""Parte el ControlIR en tramos que DataFlow puede expresar (destino qlik-mixto).

Un tramo es la secuencia máxima de `PasoDatos` contiguos que DataFlow puede traducir: fuera de
control dinámico y sin operadores pendientes (`Pending:*`), que la separan del resto. Solo se
acepta si es autocontenido: sus lecturas y escrituras están dentro del tramo, sin aristas que
crucen la frontera y con al menos `umbral` procesadores. Los tramos rechazados conservan el
motivo, para que el script los cubra.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sgm.control.modelo import Bloque, Nodo, PasoDatos
from sgm.ir.models import Plan
from sgm.qlik.dataflow.control import operadores_que_requieren_script
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowGraph, DataFlowNode
from sgm.qlik.dataflow.traduccion import map_graph

UMBRAL_POR_DEFECTO = 3
_FRONTERA = {"Source", "Target"}


@dataclass(frozen=True)
class Tramo:
    """Secuencia de operadores candidata a DataFlow, con su `.dfw` o su motivo de rechazo.

    `entradas` y `salidas` son los ids de los operadores cuyos datos cruzan la frontera del tramo:
    el script guarda las entradas antes del tramo y recarga las salidas después.
    """

    operadores: tuple[str, ...]
    procesadores: int
    dfw: dict[str, Any] | None
    motivo: str | None
    entradas: tuple[str, ...] = ()
    salidas: tuple[str, ...] = ()


def _secuencias_continuas(control: Bloque, excluidos: set[str]) -> list[list[str]]:
    """Operadores de cada tramo de `PasoDatos` contiguos; cualquier otro nodo los separa."""
    secuencias: list[list[str]] = []
    actual: list[str] = []

    def cerrar() -> None:
        nonlocal actual
        if actual:
            secuencias.append(actual)
        actual = []

    def recorrer(nodo: Nodo) -> None:
        if isinstance(nodo, Bloque):
            for hijo in nodo.cuerpo:
                recorrer(hijo)
        elif isinstance(nodo, PasoDatos):
            for op_id in nodo.operadores:
                if op_id in excluidos:
                    cerrar()
                else:
                    actual.append(op_id)
        else:
            cerrar()

    recorrer(control)
    cerrar()
    return secuencias


def _base(node_id: str) -> str:
    return node_id.split(":")[0]


def _seleccionar(grafo: DataFlowGraph, operadores: set[str]) -> tuple[list[DataFlowNode], set[str]]:
    """Nodos del tramo: procesadores de sus operadores y las fronteras que les pertenecen."""
    en_tramo: list[DataFlowNode] = []
    ids: set[str] = set()
    for nodo in grafo.nodes:
        if nodo.kind not in _FRONTERA and _base(nodo.id) in operadores:
            en_tramo.append(nodo)
            ids.add(nodo.id)
    for nodo in grafo.nodes:
        if nodo.kind == "Source" and _base(nodo.id) in operadores:
            en_tramo.append(nodo)
            ids.add(nodo.id)
        elif nodo.kind == "Target":
            origen = {arista.src for arista in grafo.edges if arista.dst == nodo.id}
            if origen and all(_base(src) in operadores for src in origen):
                en_tramo.append(nodo)
                ids.add(nodo.id)
    return en_tramo, ids


def _cortar(
    nodos: list[DataFlowNode], grafo: DataFlowGraph, ids: set[str]
) -> tuple[list[DataFlowNode], list[DataFlowEdge], tuple[str, ...], tuple[str, ...]]:
    """Sustituye las aristas que cruzan la frontera por `Source`/`Target` sintéticos.

    Un `Source` no admite entradas: una arista que entra en un `Source` se descarta, porque ese
    `Source` ya lee el dato que el script deja. Cualquier otro destino de dentro recibe un
    `Source` sintético. Una salida que sale del tramo termina en un `Target` sintético.
    """
    en_tramo = list(nodos)
    aristas: list[DataFlowEdge] = []
    kind_de = {nodo.id: nodo.kind for nodo in grafo.nodes}
    entradas: dict[str, None] = {}
    salidas: dict[str, None] = {}
    for indice, arista in enumerate(grafo.edges):
        dentro_origen = arista.src in ids
        dentro_destino = arista.dst in ids
        if dentro_origen and dentro_destino:
            aristas.append(arista)
        elif dentro_destino:
            entradas[_base(arista.src)] = None
            if kind_de[arista.dst] != "Source":
                fuente = DataFlowNode(f"frontera:entrada:{indice}", "Source", {}, "parcial")
                en_tramo.append(fuente)
                aristas.append(DataFlowEdge(fuente.id, arista.dst, arista.dataset))
        elif dentro_origen:
            salidas[_base(arista.src)] = None
            destino = DataFlowNode(f"frontera:salida:{indice}", "Target", {}, "parcial")
            en_tramo.append(destino)
            aristas.append(DataFlowEdge(arista.src, destino.id, arista.dataset, arista.src_port))
    return en_tramo, aristas, tuple(entradas), tuple(salidas)


def _evaluar(operadores: list[str], grafo: DataFlowGraph, umbral: int) -> Tramo:
    tramo = tuple(operadores)
    nodos, ids = _seleccionar(grafo, set(operadores))
    procesadores = [n for n in nodos if n.kind not in _FRONTERA]
    en_tramo, aristas, entradas, salidas = _cortar(nodos, grafo, ids)
    if len(procesadores) < umbral:
        motivo = f"menos de {umbral} procesadores"
        return Tramo(tramo, len(procesadores), None, motivo, entradas, salidas)
    try:
        dfw = serialize_local_dfw(DataFlowGraph(nodes=en_tramo, edges=aristas))
    except ValueError as error:
        return Tramo(tramo, len(procesadores), None, str(error), entradas, salidas)
    return Tramo(tramo, len(procesadores), dfw, None, entradas, salidas)


def tramos_dataflow(plan: Plan, umbral: int = UMBRAL_POR_DEFECTO) -> list[Tramo]:
    """Tramos candidatos a DataFlow del plan, aceptados o con su motivo de rechazo."""
    if plan.control is None:
        return []
    grafo = map_graph(plan.graph)
    pendientes = {
        _base(nodo.id)
        for nodo in grafo.nodes
        if nodo.kind not in _FRONTERA
        and (nodo.kind.startswith("Pending") or nodo.status == "pendiente")
    }
    excluidos = operadores_que_requieren_script(plan) | pendientes
    return [
        _evaluar(operadores, grafo, umbral)
        for operadores in _secuencias_continuas(plan.control, excluidos)
    ]
