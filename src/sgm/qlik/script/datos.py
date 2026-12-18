"""Despachador: un operador del plan a sus sentencias Qlik, sin lanzar nunca.

Cada operador se traduce dentro de un `try`: una falla interna no tumba el script, queda como
pendiente `Q-ERROR-INTERNO` con el tipo del error (plan maestro, §0.1b).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from sgm.ir.models import Operator
from sgm.qlik.script import (
    datos_agrupar,
    datos_filas,
    datos_lectura,
    datos_mapa,
    datos_transformar,
)
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia

_OMITIR = {"CONFIGURACION", "LIMPIEZA", "CONEXION_SQL"}


def _informe(op: Operator, ctx: Contexto) -> list[Sentencia]:
    ctx.tabla_de[op.id] = ""
    texto = "// Informe omitido: Qlik no imprime tablas desde el script"
    return [Sentencia(texto, ctx.evidencia(op), "reemplazado")]


def _variable(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """`select … into :v`: la variable la crea `VarDesdeDatos`; aquí solo se enlaza la tabla."""
    entradas = ctx.entradas(op)
    if entradas:
        ctx.tabla_de[op.id] = entradas[0]
    return []


def _no_soportado(op: Operator, ctx: Contexto) -> list[Sentencia]:
    razon = str(op.params.get("reason") or "")
    if razon in _OMITIR:
        return []
    codigo = str(op.params.get("pending_code") or f"Q-{razon or 'SIN-REGLA'}")
    motivo = "; ".join(op.notes) or razon or "operador sin equivalente"
    sin_efecto = re.match(
        r"(?is)^\s*proc\s+(printto|pwencode)\b", str(op.params.get("statement") or ""))
    if sin_efecto:  # PWENCODE solo escribe en el log: las credenciales van en las conexiones
        return [Sentencia(f"// PROC {sin_efecto.group(1).upper()} omitido: sin efecto en el "
                          "script de Qlik", ctx.evidencia(op), "reemplazado")]
    if re.match(r"(?is)^\s*(put|putlog)\b", str(op.params.get("statement") or "")):
        return [Sentencia("// PUT al log omitido: Qlik no escribe en el registro de SAS",
                          ctx.evidencia(op), "reemplazado")]
    if re.search(r"(?is)\binsert\s+into\s+&\w+\.?\s+values\s*\(\s*['\"]\s*(sh|bash|/)",
                 str(op.params.get("statement") or "")):
        return [ctx.pendiente(op, "Q-SIN-EJECUCION-SO",
                              "comando del sistema encolado en una tabla de comandos: Qlik Cloud "
                              "no ejecuta comandos del sistema; use una Automation")]
    return [ctx.pendiente(op, codigo, motivo)]


def _sin_regla(op: Operator, ctx: Contexto) -> list[Sentencia]:
    return [ctx.pendiente(op, "Q-OPERADOR-SIN-REGLA", f"el operador {op.kind} aún no tiene regla")]


def _mapa(op: Operator, ctx: Contexto) -> list[Sentencia]:
    return datos_mapa.mapear(op, ctx, traducir_operador)


_REGLAS: dict[str, Callable[[Operator, Contexto], list[Sentencia]]] = {
    "read": datos_lectura.leer,
    "read_file": datos_lectura.leer_archivo,
    "read_inline": datos_lectura.leer_en_linea,
    "write": datos_lectura.escribir,
    "write_file": datos_lectura.escribir_archivo,
    "drop": datos_lectura.descartar,
    "exec_sql": datos_lectura.ejecutar_sql,
    "filter": datos_transformar.filtrar,
    "derive": datos_transformar.derivar,
    "select": datos_transformar.seleccionar,
    "rename": datos_transformar.renombrar,
    "sort": datos_transformar.ordenar,
    "dedup": datos_transformar.deduplicar,
    "union": datos_transformar.unir_filas,
    "join": datos_agrupar.unir,
    "aggregate": datos_agrupar.agregar,
    "stateful_row": datos_filas.estado_suelto,
    "pivot": datos_filas.transponer,
    "map": _mapa,
    "split": datos_mapa.dividir,
    "report": _informe,
    "set_variable": _variable,
    "unsupported": _no_soportado,
}


_CON_ENTRADA = {"filter", "derive", "select", "rename", "sort", "dedup", "aggregate", "map"}


def traducir_operador(op: Operator, ctx: Contexto) -> list[Sentencia]:
    regla = _REGLAS.get(op.kind, _sin_regla)
    try:
        previas: list[Sentencia] = []
        if (op.kind in _CON_ENTRADA and not ctx.preds[op.id] and op.params.get("inputs")
                and not ctx.entradas(op)):
            ctx.entrada_o_fuente(op, previas)  # un dataset de otro programa: se carga como fuente
        if op.params.get("declared_outputs"):
            previas += datos_lectura.declaradas_vacias(op, ctx)
        return [*previas, *regla(op, ctx)]
    except Exception as error:  # noqa: BLE001 — el emisor nunca lanza; la causa queda en el script
        return [ctx.pendiente(op, "Q-ERROR-INTERNO", f"{type(error).__name__}: {error}")]
