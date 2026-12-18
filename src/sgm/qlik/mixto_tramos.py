"""Parte el ControlIR en tramos que DataFlow puede expresar (destino qlik-mixto).

Un tramo es la secuencia máxima de `PasoDatos` contiguos que DataFlow puede traducir: fuera de
control dinámico y sin operadores pendientes (`Pending:*`), que la separan del resto. Solo se
acepta si es autocontenido: sus lecturas y escrituras están dentro del tramo, sin aristas que
crucen la frontera y con al menos `umbral` procesadores y como máximo `maximo`: una secuencia
más larga se parte en tramos encadenados por QVD. Los tramos rechazados conservan el
motivo, para que el script los cubra.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any

from sgm.control.modelo import Bloque, Nodo, PasoDatos
from sgm.ir.models import Plan
from sgm.qlik.dataflow.control import operadores_que_requieren_script
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowGraph, DataFlowNode
from sgm.qlik.dataflow.traduccion import map_graph

UMBRAL_POR_DEFECTO = 3
MAXIMO_POR_DEFECTO = 15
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


class _Indice:
    """Índices del grafo, calculados una vez: cada tramo consulta solo lo que le pertenece."""

    def __init__(self, grafo: DataFlowGraph) -> None:
        self.grafo = grafo
        self.posicion = {nodo.id: i for i, nodo in enumerate(grafo.nodes)}
        self.kind_de = {nodo.id: nodo.kind for nodo in grafo.nodes}
        self.nodos_de: dict[str, list[DataFlowNode]] = {}
        for nodo in grafo.nodes:
            self.nodos_de.setdefault(_base(nodo.id), []).append(nodo)
        self.aristas_de: dict[str, list[int]] = {}
        self.origenes: dict[str, set[str]] = {}
        for indice, arista in enumerate(grafo.edges):
            self.aristas_de.setdefault(_base(arista.src), []).append(indice)
            self.aristas_de.setdefault(_base(arista.dst), []).append(indice)
            self.origenes.setdefault(arista.dst, set()).add(arista.src)

    def indices_de_aristas(self, operadores: set[str]) -> list[int]:
        """Posiciones, en orden, de las aristas que tocan algún operador del tramo."""
        return sorted({i for op in operadores for i in self.aristas_de.get(op, ())})


def _seleccionar(
    indice: _Indice, operadores: set[str], aristas: list[int]
) -> tuple[list[DataFlowNode], set[str]]:
    """Nodos del tramo: procesadores de sus operadores y las fronteras que les pertenecen."""
    propios = [n for op in operadores for n in indice.nodos_de.get(op, ())]
    candidatos = {n.id: n for n in propios}
    for i in aristas:  # un `Target` pertenece al tramo si todos sus orígenes son del tramo
        destino = indice.grafo.edges[i].dst
        if indice.kind_de.get(destino) == "Target":
            candidatos.setdefault(destino, indice.grafo.nodes[indice.posicion[destino]])
    en_tramo: list[DataFlowNode] = []
    ids: set[str] = set()
    ordenados = sorted(candidatos.values(), key=lambda n: indice.posicion[n.id])
    for nodo in ordenados:
        if nodo.kind not in _FRONTERA and _base(nodo.id) in operadores:
            en_tramo.append(nodo)
            ids.add(nodo.id)
    for nodo in ordenados:
        if nodo.kind == "Source" and _base(nodo.id) in operadores:
            en_tramo.append(nodo)
            ids.add(nodo.id)
        elif nodo.kind == "Target":
            origen = indice.origenes.get(nodo.id, set())
            if origen and all(_base(src) in operadores for src in origen):
                en_tramo.append(nodo)
                ids.add(nodo.id)
    return en_tramo, ids


def _cortar(
    nodos: list[DataFlowNode], indice: _Indice, ids: set[str], aristas_tramo: list[int]
) -> tuple[list[DataFlowNode], list[DataFlowEdge], tuple[str, ...], tuple[str, ...]]:
    """Sustituye las aristas que cruzan la frontera por `Source`/`Target` sintéticos.

    Un `Source` no admite entradas: una arista que entra en un `Source` se descarta, porque ese
    `Source` ya lee el dato que el script deja. Cualquier otro destino de dentro recibe un
    `Source` sintético. Una salida que sale del tramo termina en un `Target` sintético.
    """
    en_tramo = list(nodos)
    aristas: list[DataFlowEdge] = []
    kind_de = indice.kind_de
    entradas: dict[str, None] = {}
    salidas: dict[str, None] = {}
    for posicion in aristas_tramo:
        arista = indice.grafo.edges[posicion]
        dentro_origen = arista.src in ids
        dentro_destino = arista.dst in ids
        if dentro_origen and dentro_destino:
            aristas.append(arista)
        elif dentro_destino:
            entradas[_base(arista.src)] = None
            if kind_de[arista.dst] != "Source":
                fuente = DataFlowNode(f"frontera:entrada:{posicion}", "Source", {}, "parcial")
                en_tramo.append(fuente)
                aristas.append(DataFlowEdge(fuente.id, arista.dst, arista.dataset))
        elif dentro_origen:
            salidas[_base(arista.src)] = None
            destino = DataFlowNode(f"frontera:salida:{posicion}", "Target", {}, "parcial")
            en_tramo.append(destino)
            aristas.append(DataFlowEdge(arista.src, destino.id, arista.dataset, arista.src_port))
    return en_tramo, aristas, tuple(entradas), tuple(salidas)


def _evaluar(operadores: list[str], indice: _Indice, umbral: int, maximo: int) -> Tramo:
    tramo = tuple(operadores)
    conjunto = set(operadores)
    aristas_tramo = indice.indices_de_aristas(conjunto)
    nodos, ids = _seleccionar(indice, conjunto, aristas_tramo)
    procesadores = [n for n in nodos if n.kind not in _FRONTERA]
    en_tramo, aristas, entradas, salidas = _cortar(nodos, indice, ids, aristas_tramo)
    if len(procesadores) < umbral:
        motivo = f"menos de {umbral} procesadores"
        return Tramo(tramo, len(procesadores), None, motivo, entradas, salidas)
    if len(procesadores) > maximo:
        motivo = f"más de {maximo} procesadores en un solo operador"
        return Tramo(tramo, len(procesadores), None, motivo, entradas, salidas)
    try:
        dfw = serialize_local_dfw(DataFlowGraph(nodes=en_tramo, edges=aristas))
    except ValueError as error:
        return Tramo(tramo, len(procesadores), None, str(error), entradas, salidas)
    return Tramo(tramo, len(procesadores), dfw, None, entradas, salidas)


def _partir(operadores: list[str], grafo: DataFlowGraph, maximo: int) -> list[list[str]]:
    """Trozos consecutivos de operadores con como máximo `maximo` procesadores cada uno.

    Un operador que supera `maximo` por sí solo queda en un trozo propio, que `_evaluar` rechaza.
    """
    cuenta = Counter(_base(n.id) for n in grafo.nodes if n.kind not in _FRONTERA)
    trozos: list[list[str]] = []
    actual: list[str] = []
    suma = 0
    for operador in operadores:
        peso = cuenta[operador]
        if actual and suma + peso > maximo:
            trozos.append(actual)
            actual, suma = [], 0
        actual.append(operador)
        suma += peso
    if actual:
        trozos.append(actual)
    return trozos


def tramos_dataflow(
    plan: Plan, umbral: int = UMBRAL_POR_DEFECTO, maximo: int = MAXIMO_POR_DEFECTO
) -> list[Tramo]:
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
    indice = _Indice(grafo)
    return [
        _evaluar(trozo, indice, umbral, maximo)
        for operadores in _secuencias_continuas(plan.control, excluidos)
        for trozo in _partir(operadores, grafo, maximo)
    ]
