"""Un paso del programa SAS a los nodos de control que le corresponden (hoja del ControlIR)."""

from __future__ import annotations

import re

from sgm.control.expr_macro import parse_macro_expr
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
from sgm.frontend.macros_modelo import ENVOLTORIO_STR, MacroDynamic, split_top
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
_SYMPUT_LITERAL = re.compile(
    r"""(?is)\bcall\s+symputx?\s*\(\s*(['"])(\w+)\1\s*,\s*(['"])(.*?)\3\s*\)""")
_SYMPUT_DINAMICO = re.compile(r"(?is)\bcall\s+symputx?\s*\(")
_EXECUTE = re.compile(r"(?is)\bcall\s+execute\s*\(\s*(\w+)\s*\)")
_LET_DINAMICO = re.compile(r"(?is)^\s*%let\s+(\w+)\s*=\s*(.*?)\s*;?\s*$")
_ABORTO = re.compile(r"(?i)^\s*(%abort|abort|endsas|%return\s+abort)\b")
# `options set=VAR valor` fija una variable de entorno de la sesión SAS (hostunx, «SET System
# Option: UNIX»): sin efecto en Qlik.
_CONFIG = re.compile(
    r"(?i)^\s*(title\d*|footnote\d*|goptions|ods|dm|%global|%local|%put|%mend|%macro"
    r"|options?(?=\s+set\s*=))\b")
_REMOTO = re.compile(r"(?i)^\s*(rsubmit|endrsubmit|signon|signoff|waitfor)\b")
# `%SYSLPUT`/`%SYSRPUT` (connref, p. 74 y 209): asignan una variable de macro en la otra sesión;
# al aplanar el `RSUBMIT` hay una sola sesión y es una asignación.
_SYSLPUT = re.compile(
    r"(?is)^\s*%sys[lr]put\s+(\w+)\s*=\s*(.*?)\s*(?:/\s*remote\s*=\s*\S+)?\s*;?\s*$")
_SYSPUT_TODAS = re.compile(r"(?i)^\s*%sys[lr]put\s+_(?:all|user|global|local)_\b")
_ABRE_CONTROL = ("condición no constante", "%do con")


def _texto_del_let(valor: str) -> str:
    """`%str(x)` sin referencias es texto de macro: su interior es el valor."""
    envuelto = ENVOLTORIO_STR.match(valor)
    if envuelto and not re.search(r"[&%]", envuelto.group(1)):
        return envuelto.group(1)
    return valor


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
    if _REMOTO.match(texto) or re.match(r"(?i)^(run|quit|end)\b", texto):
        return []  # SAS/CONNECT se aplana: el cuerpo ya está en el bloque actual
    if _ABORTO.match(texto):
        return [Abortar(None, texto[:80], ev)]
    if re.match(r"(?i)^\s*%(global|local)\b", texto):
        return _declaraciones(step, ev)
    if _SYSPUT_TODAS.match(texto):
        return [Configuracion(texto, ev)]
    if syslput := _SYSLPUT.match(texto):
        valor = plantilla(_texto_del_let(syslput.group(2).strip()), ev)
        return [AsignarVar(syslput.group(1).lower(), valor, "global", ev)]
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


def _es_conexion(op: Operator) -> bool:
    return op.params.get("reason") == "CONEXION_SQL"


def _datos_sql(step: ProcSql, operadores: list[Operator], ev: Evidence) -> list[Nodo]:
    """Nodos de un PROC SQL, en el orden de sus operadores.

    Cada `execute … by` es un `SqlMotor` (su operador `exec_sql` no entra en el `PasoDatos`); un
    `select … from connection to` deja también un `SqlMotor` informativo, pero su operador `read`
    sigue en el `PasoDatos`, que es quien crea la tabla. Los `connect`/`disconnect` no dan nodo.
    """
    ejecuciones = [st for st in step.statements if st.kind == "execute"]
    consultas = [st for st in step.statements if st.kind == "select_passthrough"]
    nodos: list[Nodo] = []
    corrida: list[Operator] = []

    def cerrar() -> None:
        if corrida:
            nodos.append(PasoDatos(_ids(corrida), ev))
            corrida.clear()

    for op in operadores:
        if op.kind == "exec_sql" and ejecuciones:
            cerrar()
            st = ejecuciones.pop(0)
            nodos.append(SqlMotor(str(st.engine or ""), plantilla(st.inner_sql or "", ev),
                                  None, False, ev))
        elif _es_conexion(op):
            continue
        else:
            if op.kind == "read" and "sql" in op.params and consultas:
                st = consultas.pop(0)
                nodos.append(SqlMotor(str(st.engine or ""), plantilla(st.inner_sql or "", ev),
                                      st.target, True, ev))
            corrida.append(op)
    cerrar()
    for op in operadores:
        if op.kind == "set_variable" and op.params.get("variable"):
            separador = op.params.get("separator")
            columna = str(op.params.get("column") or op.params.get("expression") or "")
            nodos.append(VarDesdeDatos(
                str(op.params["variable"]).lower(), op.id, columna,
                "lista" if separador is not None else "primera",
                str(separador).strip("'\"") if separador is not None else None, ev))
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
    """`CALL SYMPUT` llega como fragmento dinámico justo después del DATA step que lo contiene.

    El valor puede ser una columna (`Peek`) o una expresión sobre las columnas de la última fila
    (el destino la evalúa con una carga auxiliar); el nombre debe ser un literal."""
    abre, cierra = step.text.find("("), step.text.rfind(")")
    args = split_top(step.text[abre + 1 : cierra]) if 0 <= abre < cierra else []
    nombre = re.fullmatch(r"""\s*(['"])(\w+)\1\s*""", args[0]) if args else None
    if nombre and len(args) >= 2 and ultimo:
        return [VarDesdeDatos(nombre.group(2).lower(), ultimo, args[1].strip(), "ultima", None, ev)]
    motivo = "nombre no literal o sin tabla de origen"
    return [Pendiente(step.text, "P-SYMPUT-DINAMICO", motivo, ev)]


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
        valor = plantilla(_texto_del_let(step.value.strip()), ev)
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
        if _CONFIG.match(step.text):
            return [Configuracion(step.text, ev)]
        if let := _LET_DINAMICO.match(step.text):
            expr, pendiente = parse_macro_expr(let.group(2), ev)
            if pendiente is None:
                return [AsignarVar(let.group(1).lower(), expr, "global", ev)]
            if "%" in let.group(2):  # texto mixto con funciones de macro: lo intenta el destino
                valor = plantilla(_texto_del_let(let.group(2).strip()), ev)
                return [AsignarVar(let.group(1).lower(), valor, "global", ev)]
        if literal := _SYMPUT_LITERAL.search(step.text):
            return [AsignarVar(literal.group(2).lower(), plantilla(literal.group(4), ev),
                               "global", ev)]
        if _SYMPUT_DINAMICO.search(step.text):
            return _symput(step, ultimo, ev)
        if step.detail.startswith(_ABRE_CONTROL):
            return []  # la abre el bloque de control que sus pasos ya traen
        return [Pendiente(step.text, "P-MACRO-DINAMICA-NO-MODELADA", step.detail, ev)]
    if isinstance(step, Unparsed):
        return [Pendiente(step.text, "P-NO-ANALIZADO", step.reason, ev)]
    return [Pendiente(getattr(step, "text", ""), "P-PASO-SIN-MODELO", type(step).__name__, ev)]
