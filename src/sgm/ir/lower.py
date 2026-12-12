"""Pasos sintácticos a operadores lógicos. Todo operador lleva la evidencia de su paso."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import PurePosixPath

from sgm.catalog.config import External
from sgm.frontend.datastep import DataStep
from sgm.frontend.libnames import info_libname
from sgm.frontend.macros import MacroDynamic
from sgm.frontend.steps import (
    Filename,
    Global,
    Include,
    Let,
    Libname,
    MacroCall,
    Options,
    Proc,
    ProcSql,
    Unparsed,
    XCommand,
)
from sgm.ir.builder import Builder
from sgm.ir.formatos_usuario import uses_user_formats
from sgm.ir.lower_data import lower_data
from sgm.ir.lower_ods import ODS_OUTPUT_NOTE, P_ODS_OUTPUT_DATASET, writes_dataset
from sgm.ir.lower_procs import lower_proc
from sgm.ir.lower_sql import lower_proc_sql
from sgm.ir.models import Evidence, Graph
from sgm.redaction import redact


def _evidence(item) -> Evidence:
    step = item.item
    start = getattr(step, "line", item.line)
    end = getattr(step, "end_line", start)
    return Evidence(
        file=item.file, line_start=start, line_end=end, label=item.label, call=item.call
    )


def _config(step, ev: Evidence, b: Builder, what: str) -> None:
    """Configuración de sesión o de macro: la resuelve el contexto del Job."""
    b.op(
        "unsupported",
        {"statement": what, "reason": "CONFIGURACION"},
        ev,
        status="reemplazado",
        notes=["configuración de sesión o de macro: se resuelve en el contexto del Job"],
    )


def origin_of(step) -> str:
    """Constructo SAS de origen de un paso, para el diagnóstico (`proc_sql_work`, `data_step`)."""
    if isinstance(step, DataStep):
        return "data_step"
    if isinstance(step, ProcSql):
        passthrough = all(st.kind in ("select_passthrough", "execute") for st in step.statements)
        return "proc_sql_db" if passthrough else "proc_sql_work"
    if isinstance(step, Proc):
        return f"proc_{step.name.lower()}"
    names = {
        MacroDynamic: "macro_dinamica",
        Unparsed: "no_analizado",
        Filename: "sentencia_global",
        MacroCall: "llamada_macro",
        Include: "include",
        XCommand: "comando_sistema",
        Global: "sentencia_global",
    }
    return names.get(type(step), "configuracion")


def _declared(path: str | None, externals: dict[str, External]) -> External | None:
    """Declaración de `externals.json` para un `%include`, por nombre de archivo."""
    if not path or not externals:
        return None
    return externals.get(PurePosixPath(path.replace("\\", "/")).name.lower())


def _declared_include(step: Include, spec: External, ev: Evidence, b: Builder) -> None:
    """`%include` de un archivo declarado fuera del repositorio: no es hueco. Sus variables son
    contexto del Job (`as_context`); si no lo son, queda parcial."""
    b.op(
        "unsupported",
        {
            "statement": step.text,
            "reason": "INCLUDE_DECLARADO",
            "file": spec.name,
            "defines": list(spec.defines),
            "as_context": spec.as_context,
        },
        ev,
        status="reemplazado" if spec.as_context else "parcial",
        notes=[f"%include de {spec.name} declarado en env/externals.json"],
    )


def lower_item(item, b: Builder, externals: dict[str, External] | None = None) -> None:
    """Convierte un elemento del programa (paso o dinámico) en operadores y marca su origen."""
    start = len(b.created)
    _lower_step(item, b, externals or {})
    origin = origin_of(item.item)
    for op in b.created[start:]:
        op.origin = origin


def _lower_step(item, b: Builder, externals: dict[str, External]) -> None:
    ev = _evidence(item)
    step = item.item
    if isinstance(step, (DataStep, ProcSql)) and any(
        writes_dataset(statement.text) for statement in step.statements
    ):
        # El bloque conserva su rango completo: las líneas individuales no están en todos los AST.
        b.op(
            "unsupported",
            {
                "statement": "; ".join([step.text, *(s.text for s in step.statements)]),
                "reason": "SENTENCIA_NO_SOPORTADA",
                "pending_code": P_ODS_OUTPUT_DATASET,
            },
            ev,
            status="hueco",
            notes=[ODS_OUTPUT_NOTE],
        )
    elif isinstance(step, DataStep):
        lower_data(step, ev, b)
    elif isinstance(step, ProcSql):
        lower_proc_sql(step, ev, b)
    elif isinstance(step, Proc):
        lower_proc(step, ev, b)
    elif isinstance(step, MacroDynamic):
        b.op(
            "unsupported",
            {"statement": step.text, "reason": "MACRO_DINAMICA", "detail": step.detail},
            ev,
            status="hueco",
            notes=[step.detail],
        )
    elif isinstance(step, Unparsed):
        b.op(
            "unsupported",
            {"statement": step.text, "reason": "PARSE_ERROR"},
            ev,
            status="hueco",
            notes=[step.reason],
        )
    elif isinstance(step, MacroCall):
        b.op(
            "unsupported",
            {"statement": step.text, "reason": "MACRO_NO_EXPANDIDA"},
            ev,
            status="hueco",
            notes=[f"llamada a %{step.name} que no se pudo expandir"],
        )
    elif isinstance(step, Include):
        spec = _declared(step.path, externals)
        if spec is not None:
            _declared_include(step, spec, ev, b)
        else:
            b.op(
                "unsupported",
                {"statement": step.text, "reason": "INCLUDE_EXTERNO"},
                ev,
                status="hueco",
                notes=["%INCLUDE fuera del proyecto: el contenido no se conoce"],
            )
    elif isinstance(step, XCommand):
        b.op(
            "unsupported",
            {"statement": step.text, "reason": "COMANDO_SISTEMA"},
            ev,
            status="hueco",
            notes=["comando del sistema operativo"],
        )
    elif isinstance(step, Libname):
        b.registrar_libname(info_libname(step))
        _config(step, ev, b, step.text)
    elif isinstance(step, Filename):
        b.op(
            "unsupported",
            {"statement": redact(step.text, ""), "reason": "CONFIGURACION"},
            ev,
            status="reemplazado",
            notes=["la asociación FILENAME se resuelve antes de emitir el Job"],
        )
    elif isinstance(step, (Let, Options)):
        _config(step, ev, b, getattr(step, "text", "options"))
    elif isinstance(step, Global):
        ods_dataset = writes_dataset(step.text)
        b.op(
            "unsupported",
            {
                "statement": step.text,
                "reason": "SENTENCIA_NO_SOPORTADA",
                **({"pending_code": P_ODS_OUTPUT_DATASET} if ods_dataset else {}),
            },
            ev,
            status="hueco",
            notes=[ODS_OUTPUT_NOTE if ods_dataset else "sentencia global sin regla de migración"],
        )


def lower_items(
    items: Iterable,
    graph: Graph,
    externals: dict[str, External] | None = None,
    decisiones_libnames: dict[str, dict] | None = None,
    identificadores_portables: bool = True,
) -> Builder:
    """Lowering de todo un programa. Devuelve el constructor para seguir numerando operadores."""
    builder = Builder(graph, decisiones_libnames)
    builder.identificadores_portables = identificadores_portables
    format_counts: list[int] = []
    for index, item in enumerate(items):
        start = len(builder.created)
        visible = len(builder.formatos)
        lower_item(item, builder, externals)
        builder.ops_por_item[index] = list(builder.created[start:])
        format_counts.extend([visible] * (len(builder.created) - start))
    if builder.formatos:
        for op, visible in zip(builder.created, format_counts, strict=True):
            later = {fmt.nombre for fmt in builder.formatos[visible:]}
            if later and uses_user_formats(op.params, later):
                code = "P-FORMATO-NO-DISPONIBLE"
                note = (f"Pendiente: {code}; PUT precede a la declaración del formato "
                        "(proc.pdf, p. 1181)")
                op.kind = "unsupported"
                op.status = "hueco"
                op.params.update(
                    pending_code=code, reason="FUNCION_NO_MAPEADA", statement=note,
                    untranslated=[note],
                )
                op.notes.append(note)
                builder.refresh(op)
    return builder
