"""`map` (pasos fusionados de un DATA step) y `split` (varias salidas) a sentencias Qlik.

Un `map` guarda sus pasos (`steps`) en orden y, si el DATA step tiene varias salidas, sus ramas
(`branches`: condición y datasets de salida). Cada paso se traduce con la regla de su tipo, y
cada rama es un `RESIDENT … WHERE <condición>` sobre la tabla del último paso
(`resident.md`, `load-statement.md`).
"""

from __future__ import annotations

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.nombres import tabla_de_dataset
from sgm.qlik.script.sentencias import cargar_residente


def _ramas(op: Operator, ctx: Contexto, ultima: str) -> list[Sentencia]:
    sentencias: list[Sentencia] = []
    for rama in op.params.get("branches", []):
        res = ctx.traducir(op, str(rama.get("expression") or ""), ultima)
        if res.texto is None:
            sentencias.append(ctx.pendiente(op, res.codigos[0], "; ".join(res.notas)))
            continue
        for dataset in rama.get("outputs", []):
            tabla = ctx.grafias(tabla_de_dataset(str(dataset)))
            sentencias.append(Sentencia(cargar_residente(tabla, ultima, "*", donde=res.texto),
                                        ctx.evidencia(op), res.estado,
                                        res.codigos[0] if res.codigos else None,
                                        "; ".join(res.notas) or None))
            ctx.salidas[(op.id, str(dataset))] = tabla
            ctx.campos[tabla] = ctx.campos.get(ultima)
            ctx.usos_restantes[tabla] = 1
    return sentencias


def mapear(op: Operator, ctx: Contexto, despachar) -> list[Sentencia]:
    from sgm.ir.models import Operator as Op  # sin ciclo: `despachar` llega por parámetro

    pasos = op.params.get("steps", [])
    entradas = ctx.entradas(op)
    previo = entradas[0] if entradas else None
    sentencias: list[Sentencia] = []
    ultimo_id = op.id
    ctx.preds[f"{op.id}.s0"] = list(ctx.preds[op.id])
    for i, paso in enumerate(pasos):
        sid = f"{op.id}.s{i}"
        sintetico = Op(id=sid, kind=paso["kind"], params=dict(paso.get("params", {})),
                       evidence=list(op.evidence), origin=op.origin)
        if i + 1 < len(pasos):
            ctx.preds[f"{op.id}.s{i + 1}"] = [(sid, "(interno)")]
            ctx.succs[sid] = [f"{op.id}.s{i + 1}"]
        else:
            ctx.succs[sid] = list(ctx.succs[op.id]) or [op.id]
        sentencias += despachar(sintetico, ctx)
        ultimo_id = sid
        if i == 0 and previo is None:
            break
    ultima = ctx.tabla_de.get(ultimo_id, previo)
    if ultima is None:
        return sentencias or [
            ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", "map sin tabla de entrada")]
    ctx.tabla_de[op.id] = ultima
    if op.params.get("branches"):
        sentencias += _ramas(op, ctx, ultima)
        sentencias += ctx.consumir(ultima)
    else:
        ctx.usos_restantes[ultima] = max(1, len(ctx.succs[op.id]))
    return sentencias
