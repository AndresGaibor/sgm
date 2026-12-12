"""Sentencias de PROC SQL a operadores: pass-through a base de datos, EXECUTE y SQL sobre WORK."""

from __future__ import annotations

import re

from sgm.frontend.sql import SqlStatement, parse_sql_statement
from sgm.frontend.sql_normalize import normalize
from sgm.frontend.steps import ProcSql
from sgm.ir.builder import Builder
from sgm.ir.lower_sql_ddl import lower_create_like
from sgm.ir.lower_sql_dml import lower_create_columnas, lower_delete, lower_drop, lower_insert
from sgm.ir.lower_sql_flow import lower_query
from sgm.ir.models import Evidence
from sgm.ir.sql_outer_union import SqlOuterUnionError
from sgm.ir.sql_tree import (
    SqlNotSelect,
    SqlParseError,
    SqlUnsafeIdentifier,
    build,
    validate_portable_identifiers,
)

_CREATE_TARGET = re.compile(r"(?is)^create\s+table\s+([\w.&]+)")


def _base_name(engine: str, table: str) -> str:
    return f"{engine.upper()}.{table.lower()}"


def lower_proc_sql(step: ProcSql, ev: Evidence, b: Builder) -> None:
    motores_por_alias: dict[str, str] = {}
    opciones_por_alias: dict[str, str] = {}
    for st in step.statements:
        if st.kind == "connect":
            alias = str(st.fields.get("alias") or st.engine or "").casefold()
            motor = str(st.engine or "").casefold()
            motores_por_alias[alias] = motor
            opciones_por_alias[alias] = str(st.fields.get("options") or "")
        _lower_statement(st, ev, b, motores_por_alias, opciones_por_alias)
        if st.kind == "disconnect":
            alias = str(st.engine or "").casefold()
            motores_por_alias.pop(alias, None)
            opciones_por_alias.pop(alias, None)


def _lower_create_like(st, ev, b) -> None:
    lower_create_like(st.target, st.sources[0], ev, b)


def _lower_statement(
    st: SqlStatement,
    ev: Evidence,
    b: Builder,
    motores_por_alias: dict[str, str] | None = None,
    opciones_por_alias: dict[str, str] | None = None,
) -> None:
    kind = st.kind
    motores_por_alias = motores_por_alias or {}
    opciones_por_alias = opciones_por_alias or {}
    alias = str(st.engine or "")
    motor = motores_por_alias.get(alias.casefold(), alias.casefold())
    opciones = opciones_por_alias.get(alias.casefold(), "")
    if kind == "select_passthrough":
        params = {"sql": st.inner_sql, "engine": motor}
        _anotar_conexion(params, alias, motor, opciones)
        if st.target:
            params["outputs"] = [_base_name(motor, st.target)]
        b.op("read", params, ev, placement=f"db:{motor}")
    elif kind == "execute":
        created = _CREATE_TARGET.match(st.inner_sql or "")
        inner = parse_sql_statement(st.inner_sql or "", ev.line_start)
        params = {
            "sql": st.inner_sql,
            "engine": motor,
            "inputs": [_base_name(motor, s) for s in inner.sources],
        }
        _anotar_conexion(params, alias, motor, opciones)
        if created:
            params["outputs"] = [_base_name(motor, created.group(1))]
        b.op("exec_sql", params, ev, placement=f"db:{motor}")
    elif kind in ("create_table", "select"):
        _lower_query(st, ev, b)
    elif kind == "create_like" and st.sources and st.target:
        _lower_create_like(st, ev, b)
    elif kind == "drop_table" and "&" not in (st.target or ""):
        lower_drop(st, ev, b)
    elif kind == "delete" and "&" not in (st.target or ""):
        lower_delete(st, ev, b)
    elif kind == "insert" and "&" not in (st.target or "") and lower_insert(
        st, ev, b, _lower_query
    ):
        pass
    elif kind in ("insert", "delete", "drop_table", "create_like"):
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "SQL_NO_SOPORTADO", "sql": st.text},
            ev,
            status="hueco",
            notes=[f"sentencia {kind} de PROC SQL: no es una consulta, no se traduce"],
        )
    elif kind in ("connect", "disconnect"):
        b.op(
            "unsupported",
            {"statement": kind, "engine": st.engine, "reason": "CONEXION_SQL"},
            ev,
            status="hueco",
            notes=["conexión a motor: lo resuelve la pasada de particiones y de plomería"],
        )
    elif kind == "other" and re.match(r"(?is)^\s*libname\b", st.text):
        _lower_libname(st, ev, b)
    elif kind == "other" and lower_create_columnas(st, ev, b):
        pass
    elif st.text.lstrip().startswith("%"):  # llamada de macro dentro de PROC SQL, no un PROC
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "MACRO_NO_EXPANDIDA"},
            ev,
            status="hueco",
            notes=[f"llamada de macro dentro de PROC SQL: {st.text[:60]}"],
        )
    else:
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "PROC_NO_SOPORTADO"},
            ev,
            status="hueco",
            notes=[f"sentencia SQL no reconocida: {st.text[:60]}"],
        )


def _lower_libname(st: SqlStatement, ev: Evidence, b: Builder) -> None:
    """`LIBNAME` escrito dentro de un PROC SQL: se registra igual que el paso global."""
    from sgm.frontend.libnames import info_libname
    from sgm.frontend.steps import Libname

    m = re.match(r"(?is)^\s*libname\s+(\w+)\s*(.*?)\s*;?\s*$", st.text)
    if m:
        b.registrar_libname(info_libname(Libname(m.group(1), m.group(2), ev.line_start,
                                                 ev.line_end, st.text)))
    b.op(
        "unsupported",
        {"statement": "libname", "reason": "CONFIGURACION"},
        ev,
        status="reemplazado",
        notes=["LIBNAME dentro de PROC SQL: se resuelve en el contexto del Job"],
    )


def _anotar_conexion(params: dict, alias: str, motor: str, opciones: str) -> None:
    """Conserva alias y opciones seguras solo cuando aportan información al consumidor."""
    if alias and alias.casefold() != motor.casefold():
        params["connection_alias"] = alias
    if motor.casefold() == "postgres" and opciones:
        params["connection_options"] = opciones


def _lower_query(st: SqlStatement, ev: Evidence, b: Builder) -> None:
    """Consulta de PROC SQL sobre flujo. Un texto que `sqlglot` no lee es PARSE_ERROR."""
    normalized = normalize(st.text)
    try:
        tree = build(normalized.text)
        if b.identificadores_portables:
            validate_portable_identifiers(tree)
    except SqlOuterUnionError as error:
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "SEMANTICA_DUDOSA", "sql": st.text,
             "pending_code": error.code},
            ev,
            status="hueco",
            notes=[f"Pendiente: {error.code}; {error}"],
        )
        return
    except SqlUnsafeIdentifier:
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "SQL_NO_SOPORTADO"},
            ev,
            status="hueco",
            notes=["identificador SQL fuera del formato portable para emitir en Talend"],
        )
        return
    except SqlParseError as error:
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "PARSE_ERROR", "sql": st.text},
            ev,
            status="hueco",
            notes=[f"PROC SQL que no se puede analizar: {str(error)[:80]}"],
        )
        return
    except SqlNotSelect as error:
        b.op(
            "unsupported",
            {"statement": st.text, "reason": "SENTENCIA_NO_SOPORTADA", "sql": st.text},
            ev,
            status="hueco",
            notes=[f"consulta fuera de SELECT: {error}"],
        )
        return
    lower_query(tree, normalized, ev, b)
