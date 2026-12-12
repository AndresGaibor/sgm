"""PROC TRANSPOSE: el pivote queda como hueco explícito hasta que un caso lo pida (B-8).

El constructor `pivotar` (ir/operadores.py) existe, pero no hay un componente Talend que lo emita ni
una regla demostrada de SAS para todas sus opciones. Por eso el operador sale `hueco` con su motivo
y la página de la guía (`proc.INDEX.md`, TRANSPOSE Procedure, p. 2745). El emisor lo reporta como
`P-OPERADOR-PIVOTAR`. Los parámetros estructurados (`direccion`, `by_cols`, `var_cols`, `id_col`,
`prefix`, `name`, `modelado`) son los que lee el destino Qlik; el estado `hueco` describe a Talend.
"""

from __future__ import annotations

import re

from sgm.ir.builder import Builder, qualify
from sgm.ir.models import Evidence

MOTIVO = (
    "PROC TRANSPOSE: el pivote no tiene componente todavía; sus reglas de BY, VAR e ID están en "
    "proc.pdf, TRANSPOSE Procedure, p. 2745, y no hay un caso que las pida"
)


_SENTENCIA = re.compile(r"(?is)^\s*(\w+)\b\s*(.*?);?\s*$")


def _columnas(clausula: str | None) -> list[str]:
    """Nombres de una cláusula `by`/`var`/`id` ya sin su palabra clave."""
    if not clausula:
        return []
    return clausula.strip().rstrip(";").split()[1:]


def modelar_transpose(step) -> dict:
    """Opciones de PROC TRANSPOSE (proc.pdf, p. 2745) en parámetros que un destino puede leer.

    `direccion` es `largo_a_ancho` con `ID` y `ancho_a_largo` sin él. `modelado` es verdadero solo
    cuando no hay `COPY`, `IDLABEL`, `LET`, `DELIMITER=` ni `SUFFIX=` ni más de un `ID`: esas
    opciones cambian los nombres o el contenido de la salida y no están modeladas.
    """
    sentencias = {
        m.group(1).lower(): m.group(2)
        for texto in step.body
        if (m := _SENTENCIA.match(texto))
    }
    ids = _columnas(step.clauses.get("id"))
    sin_modelar = (
        "copy" in sentencias
        or "idlabel" in sentencias
        or "let" in step.flags
        or "delimiter" in step.options
        or "suffix" in step.options
        or len(ids) > 1
    )
    return {
        "direccion": "largo_a_ancho" if ids else "ancho_a_largo",
        "by_cols": _columnas(step.clauses.get("by")),
        "var_cols": _columnas(step.clauses.get("var")),
        "id_col": ids[0] if ids else None,
        "prefix": step.options.get("prefix"),
        "name": step.options.get("name") or "_NAME_",
        "modelado": not sin_modelar,
    }


def transpose_hueco(step, ev: Evidence, b: Builder, data: str | None, out: str | None) -> None:
    """Un operador `pivot` en estado `hueco`, con lo que el paso pide y su motivo."""
    statement = "; ".join([step.text, *step.body])
    b.op(
        "pivot",
        {
            "statement": statement,
            "procedure": "transpose",
            "reason": "PROC_NO_SOPORTADO",  # el motivo que usan el informe de huecos y `explain`
            "data": data,
            "out": out,
            "inputs": [qualify(data)] if data else [],
            "outputs": [qualify(out)] if out else [],
            "by": step.clauses.get("by"),
            "var": step.clauses.get("var"),
            **modelar_transpose(step),
        },
        ev,
        status="hueco",
        notes=[MOTIVO],
    )
