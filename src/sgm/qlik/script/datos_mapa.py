"""`map` (pasos fusionados de un DATA step) y `split` (varias salidas) a sentencias Qlik.

Un `map` guarda sus pasos (`steps`) en orden y, si el DATA step tiene varias salidas, sus ramas
(`branches`: condición y datasets de salida). Cada paso se traduce con la regla de su tipo, y
cada rama es un `RESIDENT … WHERE <condición>` sobre la tabla del último paso
(`resident.md`, `load-statement.md`).
"""

from __future__ import annotations

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.datos_transformar import _entrada as entrada_de
from sgm.qlik.script.datos_transformar import _sin_entrada as sin_entrada
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.nombres import tabla_de_dataset
from sgm.qlik.script.sentencias import cargar_residente


def _ramas(op: Operator, ctx: Contexto, ultima: str) -> list[Sentencia]:
    sentencias: list[Sentencia] = []
    for rama in op.params.get("branches", []):
        if not rama.get("outputs"):  # `continue`: el flujo sigue sin escribir en ninguna tabla
            continue
        if rama.get("expression") is None:  # OUTPUT incondicional: carga todas las filas
            donde, estado, codigo, notas = None, "soportado", None, None
        else:
            res = ctx.traducir(op, str(rama["expression"]), ultima, valor=True)
            if res.texto is None:
                sentencias.append(ctx.pendiente(op, res.codigos[0], "; ".join(res.notas)))
                continue
            donde, estado = res.texto, res.estado
            codigo, notas = (res.codigos[0] if res.codigos else None), "; ".join(res.notas) or None
        for dataset in rama.get("outputs", []):
            tabla = ctx.grafias(tabla_de_dataset(str(dataset)))
            sentencias.append(Sentencia(cargar_residente(tabla, ultima, "*", donde=donde),
                                        ctx.evidencia(op), estado, codigo, notas))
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
        ctx.usos_restantes[ultima] = ctx.usos_restantes.get(ultima, 0) + len(ctx.succs[op.id])
        sentencias += ctx.consumir(ultima)  # las ramas son un uso; los sucesores, el resto
    else:
        ctx.usos_restantes[ultima] = max(1, len(ctx.succs[op.id]))
    return sentencias


def dividir(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """`split`: una salida de un DATA step (`OUTPUT t`), con condición o sin ella."""
    entrada = entrada_de(op, ctx)
    destino = str(op.params.get("target") or "")
    if entrada is None or not destino:
        return sin_entrada(op, ctx)
    condicion = str(op.params.get("condition") or "")
    donde = None
    estado, codigo, motivo = "soportado", None, None
    if condicion:
        res = ctx.traducir(op, condicion, entrada)
        if res.texto is None:
            return [ctx.pendiente(op, res.codigos[0], "; ".join(res.notas))]
        donde = res.texto
        estado, motivo = res.estado, "; ".join(res.notas) or None
        codigo = res.codigos[0] if res.codigos else None
    salida = ctx.grafias(tabla_de_dataset(destino))
    texto = cargar_residente(salida, entrada, "*", donde=donde)
    ctx.registrar(op, salida, ctx.campos.get(entrada))
    return [Sentencia(texto, ctx.evidencia(op), estado, codigo, motivo), *ctx.consumir(entrada)]
