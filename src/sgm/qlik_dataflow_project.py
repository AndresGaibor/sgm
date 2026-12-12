"""Traducción de un proyecto CPF (o un programa SAS suelto) a `.dfw` locales por componente.

Un proyecto real mezcla sentencias traducibles con otras que no lo son. Serializar el grafo
completo exigiría que todo el proyecto lo fuera, así que el grafo se parte en componentes
conexos (una cadena Source → … → Target es un componente) y cada uno se serializa por separado.
Los que no se pueden serializar quedan con su motivo; nunca se inventa un nodo.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from sgm.compile import compile_project
from sgm.qlik_dataflow import map_graph
from sgm.qlik_dataflow_cpf import parse_cpf_json
from sgm.qlik_dataflow_dfw import serialize_local_dfw
from sgm.qlik_dataflow_models import DataFlowGraph
from sgm.qlik_dataflow_passthrough import unwrap_impala_execute


@dataclass
class ComponentResult:
    """Un componente conexo del grafo DataFlow y el resultado de serializarlo."""

    index: int
    node_ids: list[str]
    kinds: dict[str, int]
    line_start: int | None
    line_end: int | None
    block: str | None
    reason: str | None = None
    document: dict[str, Any] | None = None
    data: bool = True

    @property
    def serializable(self) -> bool:
        return self.document is not None


@dataclass
class ProjectResult:
    name: str
    origin: str
    blocks: int = 0
    lines: int = 0
    gaps: int = 0
    error: str | None = None
    components: list[ComponentResult] = field(default_factory=list)
    pending_kinds: Counter[str] = field(default_factory=Counter)

    @property
    def serializable(self) -> list[ComponentResult]:
        return [component for component in self.components if component.serializable]


def program_from_cpf(text: str) -> tuple[str, list[tuple[int, str]], str]:
    """Une los bloques de código de un CPF en un programa, en orden de dependencia.

    Devuelve el programa, el inicio de cada bloque (línea 1-based, etiqueta) y el origen:
    `cpf`, o `sas` si el archivo es SAS suelto con extensión `.cpf`. Un JSON malformado o un CPF
    que el lector rechaza lanza `ValueError` con el motivo.
    """
    if not text.lstrip().startswith("{"):
        return text, [(1, "archivo")], "sas"
    project = parse_cpf_json(text)
    parts: list[str] = []
    starts: list[tuple[int, str]] = []
    line = 1
    for block in project.code_blocks():
        source = (block.source or "").rstrip("\n")
        if not source.strip():
            continue
        starts.append((line, "/".join(block.path[1:]) or block.path[0]))
        parts.append(source)
        line += source.count("\n") + 2
    return "\n\n".join(parts) + "\n", starts, "cpf"


def _components(graph: DataFlowGraph) -> list[DataFlowGraph]:
    parent = {node.id: node.id for node in graph.nodes}

    def find(value: str) -> str:
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    for edge in graph.edges:
        parent[find(edge.src)] = find(edge.dst)
    groups: dict[str, DataFlowGraph] = {}
    for node in graph.nodes:
        groups.setdefault(find(node.id), DataFlowGraph([], [])).nodes.append(node)
    for edge in graph.edges:
        groups[find(edge.src)].edges.append(edge)
    return list(groups.values())


def _block_of(line: int | None, starts: list[tuple[int, str]]) -> str | None:
    if line is None:
        return None
    label = None
    for start, name in starts:
        if start > line:
            break
        label = name
    return label


def translate_program(
    name: str, source: str, starts: list[tuple[int, str]], origin: str
) -> ProjectResult:
    """Compila, mapea a DataFlow y serializa cada componente por separado."""
    result = ProjectResult(name, origin, blocks=len(starts), lines=source.count("\n"))
    try:
        compiled, _ = compile_project({name: unwrap_impala_execute(source)})
        plan = compiled[name].plan
        graph = map_graph(plan.graph)
    except Exception as error:  # el proyecto se degrada: queda el motivo, no se aborta
        result.error = f"{type(error).__name__}: {error}"[:300]
        return result
    result.gaps = len(plan.gaps)
    for index, component in enumerate(_components(graph), start=1):
        lines = [item.line_start for node in component.nodes for item in node.evidence]
        ends = [item.line_end for node in component.nodes for item in node.evidence]
        item = ComponentResult(
            index=index,
            node_ids=[node.id for node in component.nodes],
            kinds=dict(Counter(node.kind for node in component.nodes)),
            line_start=min(lines) if lines else None,
            line_end=max(ends) if ends else None,
            block=_block_of(min(lines) if lines else None, starts),
        )
        # Un nodo suelto que no es Source ni Target (%let, OPTIONS, PUT...) no mueve datos.
        item.data = bool(component.edges) or any(
            node.kind in {"Source", "Target"} for node in component.nodes
        )
        try:
            item.document = serialize_local_dfw(component)
        except ValueError as error:
            item.reason = str(error)
        for node in component.nodes:
            if node.kind.startswith("Pending:") or node.status == "pendiente":
                result.pending_kinds[node.kind] += 1
        result.components.append(item)
    return result


def translate_cpf_text(name: str, text: str) -> ProjectResult:
    """Traduce el texto de un `.cpf`; un archivo ilegible devuelve un resultado con `error`."""
    try:
        source, starts, origin = program_from_cpf(text)
    except ValueError as error:
        return ProjectResult(name, "invalido", error=str(error)[:300])
    if not source.strip():
        return ProjectResult(name, origin, error="sin bloques de código")
    return translate_program(name, source, starts, origin)
