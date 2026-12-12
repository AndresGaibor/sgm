"""Asignaciones de un `derive`: valor, condicional simple y SELECT/WHEN como `If` anidados."""

from __future__ import annotations

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto

_ESTADO = {"soportado": 0, "parcial": 1, "pendiente": 2}


def _unir_estado(a: str, b: str) -> str:
    return a if _ESTADO[a] >= _ESTADO[b] else b


def asignacion(op: Operator, ctx: Contexto, entrada: str, a: dict) -> tuple[str, str, str, str]:
    """(campo, expresión Qlik, estado, motivo) de una asignación del `derive`."""
    objetivo = ctx.grafias(str(a["target"]))
    resultado = ctx.traducir(op, str(a.get("expression") or ""), entrada, valor=True)
    if resultado.texto is None:
        return objetivo, "", "pendiente", f"{resultado.codigos[0]}: {'; '.join(resultado.notas)}"
    texto, estado = resultado.texto, resultado.estado
    motivo = "; ".join(resultado.notas)
    condicional = a.get("conditional")
    if condicional and condicional.get("branches"):  # SELECT/WHEN u OTHERWISE: If anidados
        return _ramas_if(op, ctx, entrada, objetivo, condicional)
    if condicional:
        cond = ctx.traducir(op, str(condicional.get("condition") or ""), entrada)
        otro = condicional.get("otherwise")
        resto = ctx.traducir(op, str(otro), entrada, valor=True) if otro else None
        if cond.texto is None or (resto is not None and resto.texto is None):
            codigo = (cond if cond.texto is None else resto).codigos[0]
            return objetivo, "", "pendiente", f"{codigo}: condición o valor sin traducción"
        alterno = resto.texto if resto is not None else (
            f"[{objetivo}]" if objetivo in (ctx.campos.get(entrada) or []) else "Null()")
        texto = f"If({cond.texto}, {texto}, {alterno})"
        extra = _unir_estado(cond.estado, resto.estado if resto else "soportado")
        estado = _unir_estado(estado, extra)
    return objetivo, texto, estado, motivo


def _ramas_if(op: Operator, ctx: Contexto, entrada: str, objetivo: str,
              condicional: dict) -> tuple[str, str, str, str]:
    """`If(c1, v1, If(c2, v2, otro))` para las ramas de un SELECT/WHEN (`lestmtsref`, SELECT)."""
    estado, motivos = "soportado", []
    otro = condicional.get("otherwise")
    if otro:
        resto = ctx.traducir(op, str(otro), entrada, valor=True)
    else:
        resto = None
    if resto is not None and resto.texto is None:
        return objetivo, "", "pendiente", f"{resto.codigos[0]}: valor OTHERWISE sin traducción"
    texto = resto.texto if resto is not None else (
        f"[{objetivo}]" if objetivo in (ctx.campos.get(entrada) or []) else "Null()")
    if resto is not None:
        estado = resto.estado
    for rama in reversed(condicional["branches"]):
        cond = ctx.traducir(op, str(rama.get("condition") or ""), entrada)
        valor = ctx.traducir(op, str(rama.get("expression") or ""), entrada, valor=True)
        if cond.texto is None or valor.texto is None:
            malo = cond if cond.texto is None else valor
            return objetivo, "", "pendiente", f"{malo.codigos[0]}: rama sin traducción"
        texto = f"If({cond.texto}, {valor.texto}, {texto})"
        estado = _unir_estado(estado, _unir_estado(cond.estado, valor.estado))
        motivos += [*cond.notas, *valor.notas]
    return objetivo, texto, estado, "; ".join(motivos)
