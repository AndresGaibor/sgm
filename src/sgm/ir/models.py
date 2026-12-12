"""Modelos de la IR lógica: evidencia, columnas, operadores, aristas, grafo, jobs y plan.

Reglas de estos modelos:
1. La firma (`signature`) es la llave de overrides, huecos, plantillas y caché.
   El `id` de un operador cambia con cada compilación: no es llave persistente.
2. `evidence` es una lista. Al fusionar operadores, se unen las listas.
3. Cada pasada transforma el grafo y devuelve su registro (`PassLog`); no guarda estado propio.
"""

from __future__ import annotations

import copy
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import networkx as nx

if TYPE_CHECKING:
    from sgm.control.modelo import Bloque

from sgm.ir.formatos_usuario import FormatoUsuario

OPERATOR_KINDS = frozenset(
    {
        "read",
        "read_file",
        "filter",
        "derive",
        "rename",
        "select",
        "join",
        "lookup",
        "aggregate",
        "sort",
        "dedup",
        "union",
        "split",
        "write",
        "write_file",
        "exec_sql",
        "external_load",
        "stateful_row",
        "iterate",
        "map",
        "set_variable",
        "report",
        "unsupported",
        "pivot",
        "drop",
        "read_inline",
    }
)
STATUSES = frozenset({"soportado", "parcial", "reemplazado", "hueco"})
MATERIALIZE = frozenset({"hash", "temp_table", "file"})


@dataclass(frozen=True)
class Evidence:
    file: str
    line_start: int
    line_end: int
    label: str | None
    call: str | None = None
    # invocación de macro de origen (la más externa), "archivo:línea:nombre"


@dataclass
class Column:
    name: str
    type: str | None = None  # String, Integer, Long, Double, BigDecimal, Date, Boolean o None
    length: int | None = None
    source: str = "unknown"  # catalog, file_header, derived o unknown


@dataclass
class Operator:
    id: str
    kind: str
    params: dict[str, Any] = field(default_factory=dict)
    placement: str | None = None  # "db:<motor>", "flow" o None
    schema: list[Column] | None = None
    evidence: list[Evidence] = field(default_factory=list)
    status: str = "soportado"
    signature: str = ""
    notes: list[str] = field(default_factory=list)
    component: dict[str, Any] | None = None  # componente Talend candidato (pasada 10)
    origin: str | None = None  # constructo SAS de origen (diagnóstico; no entra en la firma)
    # Evidencia interna por expresión: no altera parámetros, firmas ni el JSON del operador.
    expression_evidence: dict[tuple[str | int, ...], list[Evidence]] = field(default_factory=dict)

    def inherit_expression_evidence(
        self, other: Operator, prefix: tuple[str | int, ...] = ()
    ) -> None:
        """Conserva los orígenes precisos al fusionar o reemplazar operadores."""
        for path, origins in other.expression_evidence.items():
            target = self.expression_evidence.setdefault(prefix + path, [])
            target.extend(ev for ev in origins if ev not in target)


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    dataset: str  # WORK.X, LIB.tabla, ruta; "@vN" si se reescribe; "(interno)" dentro de un paso
    materialize: str | None = None  # None, "hash", "temp_table", "file"


class Graph:
    """Grafo dirigido de operadores (envuelve un `networkx.MultiDiGraph`)."""

    def __init__(self) -> None:
        self._g: nx.MultiDiGraph = nx.MultiDiGraph()
        self._edges: list[Edge] | None = None

    def _tocar(self) -> None:
        """Marca la lista de aristas como vieja; se rearma en la próxima llamada a `edges`."""
        self._edges = None

    def __deepcopy__(self, memo: dict) -> Graph:
        """Copia profunda sin la caché de aristas: la copia la rearma desde su propio grafo."""
        copia = Graph()
        memo[id(self)] = copia
        copia._g = copy.deepcopy(self._g, memo)
        return copia

    def add_operator(self, op: Operator) -> None:
        if op.kind not in OPERATOR_KINDS:
            raise ValueError(f"tipo de operador desconocido: {op.kind}")
        if op.status not in STATUSES:
            raise ValueError(f"estado desconocido: {op.status}")
        self._g.add_node(op.id, op=op)

    def operator(self, op_id: str) -> Operator:
        return self._g.nodes[op_id]["op"]

    def operators(self) -> list[Operator]:
        return [data["op"] for _, data in self._g.nodes(data=True)]

    def __contains__(self, op_id: object) -> bool:
        return op_id in self._g

    def __len__(self) -> int:
        return self._g.number_of_nodes()

    def remove_operator(self, op_id: str) -> None:
        self._tocar()
        self._g.remove_node(op_id)

    def add_edge(self, edge: Edge) -> None:
        if edge.materialize is not None and edge.materialize not in MATERIALIZE:
            raise ValueError(f"materialización desconocida: {edge.materialize}")
        self._tocar()
        self._g.add_edge(edge.src, edge.dst, edge=edge)

    def edges(self) -> list[Edge]:
        """Aristas del grafo. Se arman una vez y se reusan hasta que el grafo cambia."""
        if self._edges is None:
            self._edges = [data["edge"] for _, _, data in self._g.edges(data=True)]
        return list(self._edges)

    def set_edge_materialize(self, edge: Edge, materialize: str) -> None:
        """Marca una arista como materializada (la decide la pasada de particionado)."""
        for key, data in self._g[edge.src][edge.dst].items():
            if data["edge"] == edge:
                self._tocar()
                self._g[edge.src][edge.dst][key]["edge"] = Edge(
                    edge.src, edge.dst, edge.dataset, materialize
                )
                return
        raise KeyError(f"arista no encontrada: {edge.src}->{edge.dst} {edge.dataset}")

    def bypass(self, op_id: str) -> None:
        """Quita un operador y conecta cada predecesor con cada sucesor (con el dataset de
        entrada)."""
        self._tocar()
        for pred in list(self._g.predecessors(op_id)):
            for data in list(self._g[pred][op_id].values()):
                for succ in list(self._g.successors(op_id)):
                    if succ != pred:
                        self._g.add_edge(pred, succ, edge=Edge(pred, succ, data["edge"].dataset))
        self._g.remove_node(op_id)

    def _add_once(self, edge: Edge) -> None:
        """Añade una arista salvo que ya exista una igual (mismos extremos y dataset)."""
        if edge.dst in self._g[edge.src] and any(
            d["edge"].dataset == edge.dataset for d in self._g[edge.src][edge.dst].values()
        ):
            return
        self.add_edge(edge)

    def replace(self, op_ids: list[str], new: Operator) -> None:
        """Sustituye un conjunto de operadores por `new`, reconectando las aristas que cruzan el
        borde."""
        self._tocar()
        group = set(op_ids)
        self.add_operator(new)  # antes de las aristas: el nodo nuevo tiene que existir
        for op_id in op_ids:
            for pred in list(self._g.predecessors(op_id)):
                if pred in group:
                    continue
                for data in list(self._g[pred][op_id].values()):
                    self._add_once(Edge(pred, new.id, data["edge"].dataset))
            for succ in list(self._g.successors(op_id)):
                if succ in group:
                    continue
                for data in list(self._g[op_id][succ].values()):
                    self._add_once(Edge(new.id, succ, data["edge"].dataset))
        for op_id in op_ids:
            self._g.remove_node(op_id)

    def expand(self, iterate_id: str, operators: list[Operator], edges: list[Edge]) -> None:
        """Deshace `replace`: quita el `iterate` y repone los operadores y aristas originales."""
        self._tocar()
        self._g.remove_node(iterate_id)
        for op in operators:
            self.add_operator(op)
        for edge in edges:
            if edge.src in self._g and edge.dst in self._g:
                self._add_once(edge)

    def rewire_inputs(self, op_id: str, edges: list[Edge]) -> None:
        """Sustituye las aristas de entrada de un operador por `edges`, en ese orden.

        El orden importa: la primera entrada es la fila principal de un `tMap` cuando el paso no
        dice de qué tabla parte, y un lookup solo puede usar como llave uno que llegó antes.
        """
        self._tocar()
        for pred in list(self._g.predecessors(op_id)):
            while self._g.has_edge(pred, op_id):
                self._g.remove_edge(pred, op_id)
        for edge in edges:
            if edge.src in self._g:
                self._add_once(edge)

    def topological(self) -> list[str]:
        """Ids en orden topológico (productores antes que consumidores)."""
        return list(nx.topological_sort(self._g))

    def split_edge(self, src: str, dst: str, dataset: str, new: Operator) -> None:
        """Inserta `new` entre `src` y `dst`: la arista con ese dataset pasa por `new`."""
        self._tocar()
        for key, data in list(self._g[src][dst].items()):
            if data["edge"].dataset == dataset:
                self._g.remove_edge(src, dst, key=key)
                break
        else:
            raise KeyError(f"arista no encontrada: {src}->{dst} {dataset}")
        self.add_operator(new)
        self.add_edge(Edge(src, new.id, dataset))
        self.add_edge(Edge(new.id, dst, dataset))

    def ancestors(self, op_id: str) -> set[str]:
        return set(nx.ancestors(self._g, op_id))

    def in_edges(self, op_id: str) -> list[Edge]:
        """Aristas que entran al operador, en el orden de sus predecesores."""
        return [data["edge"] for _, _, data in self._g.in_edges(op_id, data=True)]

    def out_edges(self, op_id: str) -> list[Edge]:
        return [data["edge"] for _, _, data in self._g.out_edges(op_id, data=True)]

    def descendants(self, op_id: str) -> set[str]:
        return set(nx.descendants(self._g, op_id))

    def reaches(self, src: str, dst: str) -> bool:
        return nx.has_path(self._g, src, dst)

    def successors(self, op_id: str) -> list[str]:
        return list(self._g.successors(op_id))

    def predecessors(self, op_id: str) -> list[str]:
        return list(self._g.predecessors(op_id))

    def merge(self, keep: str, drop: str) -> None:
        """Fusiona `drop` en `keep`: une la evidencia y redirige sus aristas."""
        self._tocar()
        kept, dropped = self.operator(keep), self.operator(drop)
        kept.inherit_expression_evidence(dropped)
        for ev in dropped.evidence:
            if ev not in kept.evidence:
                kept.evidence.append(ev)
        for pred in list(self._g.predecessors(drop)):
            if pred == keep:
                continue
            for data in list(self._g[pred][drop].values()):
                old = data["edge"]
                self._g.add_edge(pred, keep, edge=Edge(pred, keep, old.dataset, old.materialize))
        for succ in list(self._g.successors(drop)):
            if succ == keep:
                continue
            for data in list(self._g[drop][succ].values()):
                old = data["edge"]
                self._g.add_edge(keep, succ, edge=Edge(keep, succ, old.dataset, old.materialize))
        self._g.remove_node(drop)

    def subgraph_ids(self) -> Iterator[list[str]]:
        """Componentes débilmente conexas, cada una como lista de ids."""
        for comp in nx.weakly_connected_components(self._g):
            yield sorted(comp)


@dataclass
class Job:
    name: str
    subjobs: list[list[str]] = field(
        default_factory=list
    )  # cada subjob: ids de operadores en orden
    contexts: dict[str, Any] = field(default_factory=dict)
    context_groups: dict[str, dict[str, Any]] = field(
        default_factory=dict
    )  # selectores de ambiente
    children: list[Job] = field(default_factory=list)


@dataclass
class NotMigrated:
    op_id: str
    what: str
    talend: str
    evidence: list[Evidence]


@dataclass
class Pending:
    signature: str
    options: list[dict[str, Any]]
    default: str
    occurrences: int = 1


@dataclass
class Gap:
    signature: str
    reason: str
    evidence: list[Evidence]
    text: str = ""  # sentencia que causa el hueco, recortada


@dataclass
class Plan:
    program: str
    graph: Graph = field(default_factory=Graph)
    jobs: list[Job] = field(default_factory=list)
    not_migrated: list[NotMigrated] = field(default_factory=list)
    pending: list[Pending] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)
    joblets: list[dict[str, Any]] = field(default_factory=list)  # fase 3.7: bloques repetidos
    residuos_bloques: list[dict[str, Any]] = field(default_factory=list)  # fase 3.6
    fronteras: list[str] = field(default_factory=list)  # fase 3.5: conjuntos que otro programa lee
    # `iterate` -> lo que sustituyó (operadores y aristas originales). No se serializa: es lo que
    # permite desplegar la plantilla de nuevo cuando el emisor escribe cada instancia en línea.
    iteraciones: dict[str, dict[str, Any]] = field(default_factory=dict)
    formatos: list[FormatoUsuario] = field(default_factory=list)
    control: Bloque | None = None
