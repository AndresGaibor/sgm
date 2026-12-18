"""`DATALINES` de un DATA step a `LOAD * INLINE [...]` (`load-statement.md`, `inline`).

Solo la entrada por lista (`INPUT a b $ c;`): SAS separa por blancos, o por el `DLM=` del `INFILE`
(con `DSD`, respetando comillas). La entrada con formato o por columnas no tiene equivalente
demostrado y queda pendiente. Fuente SAS: `lestmtsref`, INPUT (entrada por lista) y DATALINES.
"""

from __future__ import annotations

import csv

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.nombres import tabla_de_dataset

_PROHIBIDOS = (",", '"', "[", "]")


def _valores(fila: str, delimitador: str | None, dsd: bool) -> list[str]:
    if delimitador is None:
        return fila.split()
    if dsd:
        return next(csv.reader([fila], delimiter=delimitador), [])
    return fila.split(delimitador)


def leer_datalines(op: Operator, ctx: Contexto) -> list[Sentencia]:
    nombres = [str(n) for n in op.params.get("input_names") or []]
    if op.params.get("input_mode") != "list" or not nombres:
        return [ctx.pendiente(op, "Q-FORMATO-ENTRADA",
                              "DATALINES con INPUT con formato o por columnas sin equivalente")]
    delimitador = op.params.get("delimiter")
    dsd = bool((op.params.get("infile_options") or {}).get("dsd"))
    filas: list[list[str]] = []
    for linea in op.params.get("datalines_data") or []:
        if not str(linea).strip():
            continue
        valores = _valores(str(linea), str(delimitador) if delimitador else None, dsd)
        filas.append(["" if v.strip() == "." else v.strip() for v in valores])
    if any(len(f) != len(nombres) or any(c in v for v in f for c in _PROHIBIDOS) for f in filas):
        return [ctx.pendiente(op, "Q-DATALINES-FORMA", "una fila de DATALINES no se puede pasar "
                              "a INLINE sin perder valores")]
    salidas = op.params.get("outputs") or []
    tabla = ctx.grafias(tabla_de_dataset(str(salidas[0]))) if salidas else ctx.temporal()
    campos = [ctx.grafias(n) for n in nombres]
    ctx.registrar(op, tabla, campos)
    cuerpo = "\n".join(", ".join(f) for f in filas)
    texto = f"[{tabla}]:\nNoConcatenate\nLOAD * INLINE [\n{', '.join(campos)}\n{cuerpo}\n];"
    return [Sentencia(texto, ctx.evidencia(op), "parcial", "Q-DATALINES-INLINE",
                      "INLINE carga los valores como texto o número según Qlik; los faltantes `.` "
                      "quedan como texto vacío y no como NULL")]
