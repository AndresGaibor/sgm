"""`drop table`, `insert` y `delete` de PROC SQL sobre tablas de flujo (WORK o sin motor).

SAS: `sqlproc.pdf`, sentencias INSERT, DELETE y DROP del PROC SQL. Cada una pasa a un operador
de flujo y no queda como hueco:

- `drop table t`            -> `drop` (`params.tables`).
- `insert into t select …`  -> la consulta produce un dataset intermedio y un `union` con
  `params.append_to = t` lo agrega a `t`.
- `insert into t values …`  -> `read_inline` (`params.rows`, texto SQL de cada valor) y el mismo
  `union`.
- `delete from t where c`   -> `filter` con `NOT (c)` que reescribe `t`; sin `where`, `1 = 0`.
  SAS no borra una fila cuando `c` es faltante, y `NOT (c)` sobre un faltante es verdadero.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from sgm.frontend.sql import SqlStatement, extract_sources
from sgm.ir.builder import Builder, qualify
from sgm.ir.models import Evidence, Operator

_WHERE = re.compile(r"(?is)\bwhere\b(.*)$")
_INSERT = re.compile(r"(?is)^insert\s+into\s+([\w.&]+)\s*(\([^)]*\))?\s*(.*)$")
_VALUES = re.compile(r"(?is)\bvalues\s*\(((?:[^()']|'(?:[^']|'')*'|\([^()]*\))*)\)")


def _valores(texto: str) -> list[str]:
    """Separa los valores de una fila por comas de primer nivel, respetando comillas."""
    piezas, actual, comilla, nivel = [], [], False, 0
    for caracter in texto:
        if caracter == "'":
            comilla = not comilla
        elif not comilla and caracter == "(":
            nivel += 1
        elif not comilla and caracter == ")":
            nivel -= 1
        if caracter == "," and not comilla and nivel == 0:
            piezas.append("".join(actual).strip())
            actual = []
        else:
            actual.append(caracter)
    piezas.append("".join(actual).strip())
    return piezas


def _union_append(
    b: Builder, ev: Evidence, destino: str, nuevo: Operator, status: str = "soportado"
) -> None:
    existente = b.read_dataset(destino, ev)
    union = b.op(
        "union",
        {"sources": [qualify(destino)], "all": True, "append_to": qualify(destino),
         "outputs": [qualify(destino)]},
        ev,
        status=status,
    )
    b.link(existente, union)
    b.link(nuevo, union)


_CREATE_COLUMNAS = re.compile(r"(?is)^\s*create\s+table\s+([\w.]+)\s*\((.*)\)\s*$")


def lower_create_columnas(st: SqlStatement, ev: Evidence, b: Builder) -> bool:
    """`CREATE TABLE t (a num, b char(3))`: una tabla vacía con esas columnas (`read_inline`)."""
    m = _CREATE_COLUMNAS.match(st.text)
    if not m:
        return False
    columnas, tipos = [], {}
    for definicion in _valores(m.group(2)):
        partes = definicion.split(None, 1)
        if not partes:
            return False
        columnas.append(partes[0].strip('"'))
        tipos[partes[0].strip('"')] = partes[1].strip() if len(partes) > 1 else ""
    b.op(
        "read_inline",
        {"rows": [], "columns": columnas, "types": tipos, "outputs": [qualify(m.group(1))],
         "statement": st.text},
        ev,
    )
    return True


def lower_drop(st: SqlStatement, ev: Evidence, b: Builder) -> None:
    b.op("drop", {"tables": [qualify(st.target or "")]}, ev)


def lower_delete(st: SqlStatement, ev: Evidence, b: Builder) -> None:
    lectura = b.read_dataset(st.target or "", ev)
    where = _WHERE.search(st.text)
    expresion = f"NOT ({where.group(1).strip()})" if where else "1 = 0"
    filtro = b.op(
        "filter", {"expression": expresion, "outputs": [qualify(st.target or "")]}, ev
    )
    b.link(lectura, filtro)


def lower_insert(
    st: SqlStatement,
    ev: Evidence,
    b: Builder,
    consulta: Callable[[SqlStatement, Evidence, Builder], None],
) -> bool:
    """True si la sentencia se bajó a operadores; False si su forma no se reconoce."""
    m = _INSERT.match(st.text.strip())
    if not m:
        return False
    destino, columnas, resto = m.group(1), m.group(2), m.group(3).strip()
    estado = "parcial" if columnas else "soportado"
    if resto.lower().startswith("select") or resto.startswith("("):
        intermedio = f"{destino.split('.')[-1]}__ins{ev.line_start}"
        texto = f"create table {intermedio} as {resto}"
        consulta(
            SqlStatement("create_table", texto, ev.line_start, target=intermedio,
                         sources=extract_sources(resto)),
            ev,
            b,
        )
        _union_append(b, ev, destino, b.created[-1], estado)
        return True
    filas = [_valores(f.group(1)) for f in _VALUES.finditer(resto)]
    if not filas:
        return False
    params: dict = {
        "rows": filas,
        "outputs": [qualify(f"{destino.split('.')[-1]}__ins")],
        "statement": st.text,  # los pasos de fontanería y de cargas buscan en este texto
    }
    if columnas:
        params["columns"] = [c.strip() for c in columnas.strip("()").split(",")]
    _union_append(b, ev, destino, b.op("read_inline", params, ev), estado)
    return True
