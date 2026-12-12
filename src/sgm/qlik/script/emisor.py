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
from sgm.qlik.script.puentes import DESCRIPCION_RUTA, VARIABLE_RUTA, Cortes, Puente
from sgm.qlik.script.validar import validar_programa

ENTORNO = "$(Must_Include=lib://sgm_config/entorno.qvs);"


def _datos_leidos_por_variables(b: m.Bloque, plan: Plan) -> list[str]:
    """Operadores cuya tabla lee un `VarDesdeDatos` que no nace de un `set_variable`
    (`CALL SYMPUT`): cuentan como un consumidor más al decidir cuándo liberar la tabla."""
    ids: list[str] = []

    def visitar(n) -> None:
        if isinstance(n, m.VarDesdeDatos):
            if n.operador in plan.graph and plan.graph.operator(n.operador).kind != "set_variable":
                ids.append(n.operador)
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


_ABRE = ("IF ", "FOR ", "DO ", "SUB ")
_CIERRA = ("END IF", "NEXT", "LOOP", "END SUB")


def _dividir(
    nombre: str, sentencias: list[Sentencia], bloques: list[tuple[int, str]] | None
) -> list[Seccion]:
    """Una sección por bloque de código del CPF (subflujo o paso); sin bloques, una sola.

    Solo se corta entre sentencias de primer nivel: un IF/FOR/DO abierto no se parte.
    """
    if not bloques:
        return [Seccion(nombre, sentencias)]
    inicios = sorted(bloques)
    secciones: list[Seccion] = []
    sin_linea: list[Sentencia] = []
    profundidad, actual = 0, -1
    for s in sentencias:
        if not secciones and (s.evidencia is None or not inicios):
            sin_linea.append(s)  # la cabecera (ErrorMode, entorno) va en la primera pestaña
            continue
        linea = s.evidencia.line_start if s.evidencia is not None else None
        if profundidad == 0 and linea is not None:
            indice = max((i for i, (inicio, _) in enumerate(inicios) if inicio <= linea),
                         default=0)
            if indice != actual or not secciones:
                actual = indice
                etiqueta = inicios[indice][1] or nombre
                secciones.append(Seccion(f"{indice + 1:03d} {etiqueta}", sin_linea))
                sin_linea = []
        if not secciones:
            secciones.append(Seccion(nombre, sin_linea))
            sin_linea = []
        secciones[-1].sentencias.append(s)
        if s.texto.startswith(_ABRE):
            profundidad += 1
        elif s.texto.startswith(_CIERRA):
            profundidad = max(0, profundidad - 1)
    if not secciones:
        secciones.append(Seccion(nombre, sin_linea))
    return secciones


def emitir_plan(
    plan: Plan,
    nombre: str | None = None,
    fuente: str | None = None,
    bloques: list[tuple[int, str]] | None = None,
    puentes: list[Puente] | None = None,
) -> Programa:
    """Traduce el plan. Nunca lanza: lo que falla queda como sentencia pendiente.

    `fuente` es el texto SAS del programa: con él, cada pendiente deja comentado el SAS original.
    `bloques` son los inicios (línea, etiqueta) de los bloques de un CPF: cada uno es una pestaña.
    `puentes` son los tramos que ejecuta DataFlow en el modo mixto: el script los sustituye por
    su intercambio en QVD (ver `puentes.py`).
    """
    programa = Programa(nombre or plan.program.rsplit(".", 1)[0])
    ctx = Contexto(plan, programa, fuente)
    cortes = Cortes(puentes, plan, ctx) if puentes else None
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
        if cortes is not None and cortes.cubre(op_id):
            return cortes.pasar(op_id, emitir_op)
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

    for nodo_id in _datos_leidos_por_variables(control, plan):
        ctx.usos_extra[nodo_id] += 1
    cuerpo = traducir_bloque(control, ctx, datos)
    cuerpo += [s for op_id in sorted(extras - ctx.emitidos) for s in emitir_op(op_id)]
    cabecera = [Sentencia("SET ErrorMode = 1;"), Sentencia(ENTORNO)]
    programa.secciones = _dividir(programa.nombre, [*cabecera, *cuerpo], bloques)
    if cortes is not None:
        programa.puentes = cortes.registro_ordenado()
        programa.rutas[VARIABLE_RUTA] = DESCRIPCION_RUTA
    programa.validacion = [f"{h.codigo}: {h.motivo}" for h in validar_programa(programa)]
    return programa
