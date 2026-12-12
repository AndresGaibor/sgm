"""Plan (`control` + `graph`) a un `Programa` de script Qlik.

Recorre `plan.control` en orden. Cada `PasoDatos` emite sus operadores; los operadores que el
lowering no puso en el árbol (las lecturas y escrituras que crea la pasada 1) se emiten cuando su
vecino ya salió: una lectura antes de su primer consumidor y una escritura tras su productor.
"""

from __future__ import annotations

from sgm.control import modelo as m
from sgm.ir.models import Evidence, Plan
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.control import traducir_bloque
from sgm.qlik.script.datos import traducir_operador
from sgm.qlik.script.modelo import Programa, Seccion, Sentencia

ENTORNO = "$(Must_Include=lib://sgm_config/entorno.qvs);"


def _ids_en_control(b: m.Bloque) -> set[str]:
    ids: set[str] = set()

    def visitar(n) -> None:
        if isinstance(n, m.PasoDatos):
            ids.update(n.operadores)
        elif isinstance(n, m.Bloque):
            for hijo in n.cuerpo:
                visitar(hijo)
        elif isinstance(n, m.Si):
            visitar(n.entonces)
            if n.sino is not None:
                visitar(n.sino)
        elif isinstance(n, (m.Repetir, m.RepetirMientras)):
            visitar(n.cuerpo)

    visitar(b)
    return ids


def emitir_plan(plan: Plan, nombre: str | None = None, fuente: str | None = None) -> Programa:
    """Traduce el plan. Nunca lanza: lo que falla queda como sentencia pendiente.

    `fuente` es el texto SAS del programa: con él, cada pendiente deja comentado el SAS original.
    """
    programa = Programa(nombre or plan.program.rsplit(".", 1)[0])
    ctx = Contexto(plan, programa, fuente)
    control = plan.control or m.Bloque((), Evidence(plan.program, 1, 1, None))
    propios = _ids_en_control(control)
    # La pasada 1 es la única que crea operadores fuera del lowering: las escrituras finales `w…`.
    extras = {
        op.id for op in plan.graph.operators() if op.kind == "write" and op.id.startswith("w")
    }
    extras -= propios

    def emitir_op(op_id: str) -> list[Sentencia]:
        if op_id in ctx.emitidos or op_id not in plan.graph:
            return []
        salida: list[Sentencia] = []
        for src, _ in ctx.preds[op_id]:
            if src in extras and src not in ctx.emitidos:
                salida += emitir_op(src)
        ctx.emitidos.add(op_id)
        salida += traducir_operador(plan.graph.operator(op_id), ctx)
        for dst in ctx.succs[op_id]:
            if dst in extras and all(s in ctx.emitidos for s, _ in ctx.preds[dst]):
                salida += emitir_op(dst)
        return salida

    def datos(ids: tuple[str, ...], _ev: Evidence) -> list[Sentencia]:
        salida: list[Sentencia] = []
        for op_id in ids:
            salida += emitir_op(op_id)
        return salida

    cuerpo = traducir_bloque(control, ctx, datos)
    cuerpo += [s for op_id in sorted(extras - ctx.emitidos) for s in emitir_op(op_id)]
    cabecera = [Sentencia("SET ErrorMode = 1;"), Sentencia(ENTORNO)]
    programa.secciones.append(Seccion(programa.nombre, [*cabecera, *cuerpo]))
    return programa
