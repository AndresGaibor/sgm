"""Un paso del programa SAS a los nodos de control que le corresponden (hoja del ControlIR)."""

from __future__ import annotations

import re

from sgm.control.modelo import (
    Abortar,
    AsignarVar,
    ComandoSistema,
    Configuracion,
    EjecucionDinamica,
    Incluir,
    Lit,
    Llamar,
    Nodo,
    Notificar,
    PasoDatos,
    Pendiente,
    Plantilla,
    SqlMotor,
    Transferir,
    Var,
    VarDesdeDatos,
)
from sgm.frontend.datastep import DataStep
from sgm.frontend.macros_modelo import MacroDynamic, split_top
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
from sgm.ir.models import Evidence, Operator

_REF = re.compile(r"&([A-Za-z_]\w*)\.?")
_SYMPUT = re.compile(r"(?is)\bcall\s+symputx?\s*\(\s*(['\"])(\w+)\1\s*,\s*(\w+)\s*[,)]")
_SYMPUT_DINAMICO = re.compile(r"(?is)\bcall\s+symputx?\s*\(")
_EXECUTE = re.compile(r"(?is)\bcall\s+execute\s*\(\s*(\w+)\s*\)")
_INTO = re.compile(
    r"(?is)\bselect\s+(.*?)\s+into\s*:\s*(\w+)(?:\s+separated\s+by\s+(['\"])(.*?)\3)?\s+from\b"
)
_ABORTO = re.compile(r"(?i)^\s*(%abort|abort|endsas|%return\s+abort)\b")
_CONFIG = re.compile(r"(?i)^\s*(title\d*|footnote\d*|goptions|ods|dm|%global|%local)\b")
_REMOTO = re.compile(r"(?i)^\s*(rsubmit|endrsubmit|signon|signoff)\b")
_ABRE_CONTROL = ("condición no constante", "%do con")


def plantilla(texto: str, ev: Evidence) -> Plantilla:
    """Parte `texto` en literales y referencias `&x` (que quedan como `Var`)."""
    partes: list[str | Var] = []
    pos = 0
    for m in _REF.finditer(texto):
        if m.start() > pos:
            partes.append(texto[pos : m.start()])
        partes.append(Var(m.group(1).lower(), ev))
        pos = m.end()
    if pos < len(texto):
        partes.append(texto[pos:])
    return Plantilla(tuple(partes), ev)


def _ids(operadores: list[Operator]) -> tuple[str, ...]:
    return tuple(op.id for op in operadores)


def _declaraciones(step: Global, ev: Evidence) -> list[Nodo]:
    palabra, _, resto = step.text.strip().partition(" ")
    alcance = "local" if palabra.lower() == "%local" else "global"
    return [AsignarVar(n, Lit(None, ev), alcance, ev) for n in resto.replace(",", " ").split()]


def _global(step: Global, ev: Evidence) -> list[Nodo]:
    texto = step.text.strip()
    if _REMOTO.match(texto) or re.match(r"(?i)^(run|quit)\b", texto):
        return []  # SAS/CONNECT se aplana: el cuerpo ya está en el bloque actual
    if _ABORTO.match(texto):
        return [Abortar(None, texto[:80], ev)]
    if re.match(r"(?i)^\s*%(global|local)\b", texto):
        return _declaraciones(step, ev)
    if _CONFIG.match(texto):
        return [Configuracion(texto, ev)]
    return [Pendiente(texto, "P-SENTENCIA-GLOBAL", "sentencia global sin modelo", ev)]


def _filename(step: Filename, ev: Evidence) -> list[Nodo]:
    texto = step.value.strip().lower()
    if texto.startswith("email"):
        return [Notificar({"referencia": step.name}, ev)]
    if texto.startswith("pipe"):
        return [ComandoSistema(f"filename {step.name} pipe", "pipe", ev)]
    return [Configuracion(f"filename {step.name}", ev)]


def _datos_sql(step: ProcSql, operadores: list[Operator], ev: Evidence) -> list[Nodo]:
    nodos: list[Nodo] = []
    for st in step.statements:
        if st.kind == "execute":
            nodos.append(SqlMotor(str(st.engine or ""), plantilla(st.inner_sql or "", ev),
                                  None, False, ev))
        elif st.kind == "select_passthrough":
            nodos.append(SqlMotor(str(st.engine or ""), plantilla(st.inner_sql or "", ev),
                                  st.target, True, ev))
    propios = [
        op for op in operadores
        if op.kind != "exec_sql"
        and not (op.kind == "read" and "sql" in op.params)
        and op.params.get("reason") != "CONEXION_SQL"
    ]
    if propios:
        nodos.insert(0, PasoDatos(_ids(propios), ev))
        for st in step.statements:
            if m := _INTO.search(st.text):
                modo = "lista" if m.group(4) is not None else "primera"
                nodos.append(
                    VarDesdeDatos(m.group(2).lower(), propios[-1].id, m.group(1).strip(),
                                  modo, m.group(4), ev)
                )
    return nodos


def _datos_data(step: DataStep, operadores: list[Operator], ev: Evidence) -> list[Nodo]:
    nodos: list[Nodo] = [PasoDatos(_ids(operadores), ev)] if operadores else []
    ultimo = operadores[-1].id if operadores else ""
    for st in step.statements:
        if m := _EXECUTE.search(st.text):
            nodos.append(EjecucionDinamica(ultimo, m.group(1), ev))
    return nodos


def _llamada(step: MacroCall, ev: Evidence) -> Llamar:
    argumentos: list[tuple[str, object]] = []
    for i, arg in enumerate(split_top(step.args) if step.args else [], 1):
        nombre, igual, valor = arg.partition("=")
        if igual and nombre.strip().isidentifier():
            argumentos.append((nombre.strip().lower(), plantilla(valor.strip(), ev)))
        else:
            argumentos.append((f"_{i}", plantilla(arg.strip(), ev)))
    return Llamar(step.name.lower(), tuple(argumentos), False, ev)  # type: ignore[arg-type]


def _proc(step: Proc, operadores: list[Operator], ev: Evidence) -> list[Nodo]:
    if step.name.lower() in {"upload", "download"}:
        tabla = step.options.get("data") or step.options.get("out") or ""
        return [Transferir(tabla, step.name.lower(), ev)]  # type: ignore[arg-type]
    return [PasoDatos(_ids(operadores), ev)] if operadores else []


def _symput(step: MacroDynamic, ultimo: str, ev: Evidence) -> list[Nodo]:
    """`CALL SYMPUT` llega como fragmento dinámico justo después del DATA step que lo contiene."""
    if m := _SYMPUT.search(step.text):
        return [VarDesdeDatos(m.group(2).lower(), ultimo, m.group(3), "ultima", None, ev)]
    return [Pendiente(step.text, "P-SYMPUT-DINAMICO", "nombre o valor sin columna simple", ev)]


def hoja(
    step: object, operadores: list[Operator], ev: Evidence, ultimo: str = ""
) -> list[Nodo]:
    """Nodos de control de un paso. `operadores` son los que `lower_items` creó para él;
    `ultimo` es el último operador de datos visto (origen de `CALL SYMPUT`)."""
    if isinstance(step, ProcSql):
        return _datos_sql(step, operadores, ev)
    if isinstance(step, DataStep):
        return _datos_data(step, operadores, ev)
    if isinstance(step, Proc):
        return _proc(step, operadores, ev)
    if isinstance(step, Let):
        valor = plantilla(step.value.strip(), ev)
        return [AsignarVar(step.name.lower(), valor, "global", ev)]
    if isinstance(step, Global):
        return _global(step, ev)
    if isinstance(step, (Options, Libname)):
        return [Configuracion(step.text, ev)]
    if isinstance(step, Filename):
        return _filename(step, ev)
    if isinstance(step, XCommand):
        return [ComandoSistema(step.command, "x", ev)]
    if isinstance(step, Include):
        return [Incluir(step.path or "", False, ev)]
    if isinstance(step, MacroCall):
        return [_llamada(step, ev)]
    if isinstance(step, MacroDynamic):
        if _SYMPUT_DINAMICO.search(step.text):
            return _symput(step, ultimo, ev)
        if step.detail.startswith(_ABRE_CONTROL):
            return []  # la abre el bloque de control que sus pasos ya traen
        return [Pendiente(step.text, "P-MACRO-DINAMICA-NO-MODELADA", step.detail, ev)]
    if isinstance(step, Unparsed):
        return [Pendiente(step.text, "P-NO-ANALIZADO", step.reason, ev)]
    return [Pendiente(getattr(step, "text", ""), "P-PASO-SIN-MODELO", type(step).__name__, ev)]
