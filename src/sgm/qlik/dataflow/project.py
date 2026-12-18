"""Traducción de un proyecto CPF (o un programa SAS suelto) a `.dfw` locales por componente.

Un proyecto real mezcla sentencias traducibles con otras que no lo son. Serializar el grafo
completo exigiría que todo el proyecto lo fuera, así que el grafo se parte en componentes
conexos (una cadena Source → … → Target es un componente) y cada uno se serializa por separado.
Los que no se pueden serializar quedan con su motivo; nunca se inventa un nodo.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from sgm.catalog.config import Env, load_env
from sgm.compile import compile_project
from sgm.ingest.cpf_programa import program_from_cpf
from sgm.ir.desplegar import plan_desplegado
from sgm.qlik.dataflow.control import CODIGO, operadores_que_requieren_script
from sgm.qlik.dataflow.dfw import serialize_local_dfw
from sgm.qlik.dataflow.libnames import explicit_libnames
from sgm.qlik.dataflow.models import DataFlowGraph
from sgm.qlik.dataflow.passthrough import unwrap_impala_execute
from sgm.qlik.dataflow.traduccion import map_graph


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
    requiere_script: int = 0  # operadores fuera por control dinámico o macros (QDF-REQUIERE-SCRIPT)
    error: str | None = None
    components: list[ComponentResult] = field(default_factory=list)
    pending_kinds: Counter[str] = field(default_factory=Counter)
    external_requirements: list[str] = field(default_factory=list)
    unresolved_macros: list[str] = field(default_factory=list)

    @property
    def serializable(self) -> list[ComponentResult]:
        return [component for component in self.components if component.serializable]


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
    name: str, source: str, starts: list[tuple[int, str]], origin: str,
    external_files: dict[str, str] | None = None,
) -> ProjectResult:
    """Compila, mapea a DataFlow y serializa cada componente por separado."""
    result = ProjectResult(name, origin, blocks=len(starts), lines=source.count("\n"))
    try:
        env: Env | None = None
        if external_files:
            env = load_env()
            env.external_files.update(external_files)
        compiled, analysis = compile_project({name: unwrap_impala_execute(source)}, env=env)
        decisions = explicit_libnames(analysis, name)
        if decisions:
            compiled, analysis = compile_project(
                {name: unwrap_impala_execute(source)}, env=env, libname_decisions=decisions,
            )
            # El lowering conserva outputs de lectores DB para Talend. En DataFlow
            # son fuentes y no deben convertirse en destinos de escritura.
            graph = compiled[name].plan.graph
            for operator in graph.operators():
                if operator.kind == "read" and operator.params.get("engine"):
                    for successor in graph.successors(operator.id):
                        sink = graph.operator(successor)
                        if (sink.kind == "write" and sink.id.startswith("w")
                                and sink.params.get("dataset") == operator.params.get("dataset")):
                            graph.remove_operator(successor)
                    operator.params.pop("outputs", None)
        result.external_requirements = sorted({
            re.split(r"[/\\]", raw)[-1].strip("' \"")
            for _, raw, _ in analysis.unresolved_includes
            if re.fullmatch(r"[\w./\\-]+", raw)
        })
        result.unresolved_macros = sorted({
            match[1].lower()
            for op in compiled[name].plan.graph.operators()
            if op.kind == "unsupported" and op.params.get("reason") == "MACRO_NO_EXPANDIDA"
            for match in [re.match(r"%([A-Za-z_]\w*)", str(op.params.get("statement", "")))]
            if match
        })
        plan, _ = plan_desplegado(compiled[name].plan)
        graph = map_graph(plan.graph, plan.formatos)
        fuera = operadores_que_requieren_script(plan)
        if fuera:
            quitar = {n.id for n in graph.nodes if n.id.split(".")[0] in fuera}
            result.requiere_script = len(quitar)
            result.pending_kinds[CODIGO] += len(quitar)
            graph = DataFlowGraph(
                [n for n in graph.nodes if n.id not in quitar],
                [e for e in graph.edges if e.src not in quitar and e.dst not in quitar],
            )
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


def translate_cpf_text(
    name: str, text: str, external_files: dict[str, str] | None = None
) -> ProjectResult:
    """Traduce el texto de un `.cpf`; un archivo ilegible devuelve un resultado con `error`."""
    try:
        source, starts, origin = program_from_cpf(text)
    except ValueError as error:
        return ProjectResult(name, "invalido", error=str(error)[:300])
    if not source.strip():
        return ProjectResult(name, origin, error="sin bloques de código")
    return translate_program(name, source, starts, origin, external_files)
