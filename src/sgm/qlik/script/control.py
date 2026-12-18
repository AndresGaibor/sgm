"""`Plan.control` a sentencias Qlik: variables, condiciones, bucles, SQL del motor y avisos.

Cada nodo cita su documentación en `docs/referencia/qlik/`: `set.md`, `let.md`, `if.md`, `for.md`,
`do.md`, `exit.md`, `trace.md`, `include.md`, `call.md`, `sql.md`, `peek.md`. Lo que Qlik Cloud no
puede hacer (comandos del sistema, correo) queda como pendiente con su código.
"""

from __future__ import annotations

import re
from dataclasses import replace

from sgm.control import modelo as m
from sgm.ir.models import Evidence, Operator
from sgm.qlik.expresiones import render
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.control_expr import traducir
from sgm.qlik.script.control_plantilla import traducir_plantilla_macro
from sgm.qlik.script.datos_lectura import _conexion
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.nombres import literal
from sgm.qlik.script.plantillas import plantilla_texto


def _texto_plantilla(p: m.Plantilla) -> str:
    return "".join(x if isinstance(x, str) else f"$({x.name})" for x in p.partes)


def _pendiente(nodo, codigo: str, motivo: str, sas: str = "", ctx: Contexto | None = None
               ) -> Sentencia:
    original = sas or (ctx.sas_de(nodo.evidence) if ctx is not None else None)
    return Sentencia(f"// Pendiente: {codigo} — {motivo}", nodo.evidence, "pendiente", codigo,
                     motivo, original or None)


def _pend(ctx: Contexto, n, codigo: str, motivo: str, sas: str = "") -> Sentencia:
    return _pendiente(n, codigo, motivo, sas, ctx)


def _sangrar(sentencias: list[Sentencia]) -> list[Sentencia]:
    return [replace(s, sangria=s.sangria + 1) for s in sentencias]


def _asignar(n: m.AsignarVar, ctx: Contexto) -> list[Sentencia]:
    nombre = n.nombre
    if isinstance(n.valor, m.Plantilla):
        texto = _texto_plantilla(n.valor)
        if "%" in texto:
            crudo = "".join(x if isinstance(x, str) else f"&{x.name}." for x in n.valor.partes)
            res = traducir_macro(crudo, n) or traducir_plantilla_macro(crudo, n.evidence)
            if res is not None:
                return [Sentencia(f"LET {nombre} = {res.texto};", n.evidence, res.estado,
                                  res.codigos[0] if res.codigos else None,
                                  "; ".join(res.notas) or None)]
            return [_pend(ctx, n, "P-MACRO-EXPR", "expresión de macro sin modelo", texto)]
        return [Sentencia(f"SET {nombre} = {texto};", n.evidence)]
    res = traducir(n.valor)
    if res.texto is None:
        return [_pend(ctx, n, res.codigos[0], "; ".join(res.notas))]
    return [Sentencia(f"LET {nombre} = {res.texto};", n.evidence, res.estado)]


def traducir_macro(texto: str, n: m.AsignarVar):
    from sgm.control.expr_macro import parse_macro_expr

    expr, pendiente = parse_macro_expr(texto, n.evidence)
    if pendiente is not None:
        return None
    res = traducir(expr)
    return res if res.texto is not None else None


def _desde_datos(n: m.VarDesdeDatos, ctx: Contexto) -> list[Sentencia]:
    tabla = ctx.tabla_de.get(n.operador)
    if tabla is None and n.operador in ctx.fallidos:
        tabla = ctx.tabla_pendiente(n.operador)
    if tabla is None:
        return [_pend(ctx, n, "Q-VARIABLE-SIN-TABLA", f"la tabla de {n.operador} no existe")]
    de_sql = (n.operador in ctx.plan.graph
              and ctx.plan.graph.operator(n.operador).kind == "set_variable")
    if not de_sql and not re.fullmatch(r"\w+", n.columna.strip()):
        return _desde_expresion(n, ctx, tabla)
    col = ctx.grafias(n.columna)
    if n.modo in {"primera", "ultima"}:
        fila = 0 if n.modo == "primera" else -1
        return [Sentencia(f"LET {n.nombre} = Peek({literal(col)}, {fila}, {literal(tabla)});",
                          n.evidence), *ctx.consumir(tabla)]
    tmp = ctx.temporal()
    sep = literal(n.separador or "")
    return [
        Sentencia(
            f"[{tmp}]:\nNoConcatenate\nLOAD Concat([{col}], {sep}) AS [_v]\nRESIDENT [{tabla}];",
            n.evidence),
        Sentencia(f"LET {n.nombre} = Peek('_v', 0, {literal(tmp)});", n.evidence),
        Sentencia(f"DROP TABLE [{tmp}];"),
        *ctx.consumir(tabla),
    ]


def _desde_expresion(n: m.VarDesdeDatos, ctx: Contexto, tabla: str) -> list[Sentencia]:
    """Valor que es una expresión sobre la tabla (`CALL SYMPUT('v', f(col))`): carga auxiliar."""
    res = render(n.columna, "script", columna=lambda _t, c: ctx.grafias(c),
                 formatos={f.nombre: f for f in ctx.plan.formatos})
    if res.texto is None:
        return [_pend(ctx, n, res.codigos[0], "; ".join(res.notas))]
    tmp = ctx.temporal()
    fila = 0 if n.modo == "primera" else -1
    return [
        Sentencia(f"[{tmp}]:\nNoConcatenate\nLOAD {res.texto} AS [_v]\nRESIDENT [{tabla}];",
                  n.evidence, res.estado,
                  res.codigos[0] if res.codigos else None, "; ".join(res.notas) or None),
        Sentencia(f"LET {n.nombre} = Peek('_v', {fila}, {literal(tmp)});", n.evidence),
        Sentencia(f"DROP TABLE [{tmp}];"),
        *ctx.consumir(tabla),
    ]


def _si(n: m.Si, ctx: Contexto, bloque) -> list[Sentencia]:
    res = traducir(n.cond)
    if res.texto is None:
        return [_pend(ctx, n, res.codigos[0], "; ".join(res.notas))]
    out = [Sentencia(f"IF {res.texto} THEN", n.evidence, res.estado)]
    out += _sangrar(bloque(n.entonces, ctx))
    alterno = _sangrar(bloque(n.sino, ctx)) if n.sino is not None else []
    if alterno:
        out.append(Sentencia("ELSE"))
        out += alterno
    out.append(Sentencia("END IF"))
    return out


def _repetir(n: m.Repetir, ctx: Contexto, bloque) -> list[Sentencia]:
    d, h, p = traducir(n.desde), traducir(n.hasta), traducir(n.paso)
    if None in (d.texto, h.texto, p.texto):
        return [_pend(ctx, n, "P-MACRO-EXPR", "límites del bucle sin equivalente")]
    paso = "" if p.texto == "1" else f" STEP {p.texto}"
    return ([Sentencia(f"FOR {n.var} = {d.texto} TO {h.texto}{paso}", n.evidence)]
            + _sangrar(bloque(n.cuerpo, ctx)) + [Sentencia(f"NEXT {n.var}")])


def _mientras(n: m.RepetirMientras, ctx: Contexto, bloque) -> list[Sentencia]:
    res = traducir(n.cond)
    if res.texto is None:
        return [_pend(ctx, n, res.codigos[0], "; ".join(res.notas))]
    palabra = "UNTIL" if n.hasta else "WHILE"
    return ([Sentencia(f"DO {palabra} {res.texto}", n.evidence)]
            + _sangrar(bloque(n.cuerpo, ctx)) + [Sentencia("LOOP")])


def _sql_motor(n: m.SqlMotor, ctx: Contexto) -> list[Sentencia]:
    if n.devuelve_filas:
        return []  # su operador `read` está en el PasoDatos y crea la tabla
    sql = _texto_plantilla(n.sql)
    config = (f"activar «Allow non-SELECT queries» en la conexión de {n.motor}: "
              "SQL … !EXECUTE_NON_SELECT_QUERY lo exige")
    return [
        Sentencia(_conexion(ctx, n.motor or "impala", n.motor), n.evidence),
        Sentencia(f"SQL {sql} !EXECUTE_NON_SELECT_QUERY;", n.evidence, config=config),
    ]


def _incluir(n: m.Incluir, ctx: Contexto) -> list[Sentencia]:
    archivo = n.archivo.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    base = archivo.rsplit(".", 1)[0] or archivo
    ctx.programa.decisiones.append(
        f"%include de {archivo}: no está en el proyecto ni en --externos")
    return [
        Sentencia(f"$(Must_Include=lib://sgm_config/{base}.qvs);", n.evidence, "pendiente",
                  "P-INCLUDE-EXTERNO",
                  "el archivo incluido no se conoce: aporte su contenido con --externos o "
                  "conviértalo y publíquelo en el espacio sgm_config",
                  config=f"aporte el archivo {archivo} (%include) o su versión .qvs"),
    ]


# Macros del visor de SAS Studio: abren o cierran una tabla en la interfaz, sin efecto en Qlik.
_VISOR_STUDIO = {"web_open_table", "web_drop_table"}


def _llamar(n: m.Llamar, ctx: Contexto) -> list[Sentencia]:
    if n.rutina.lower() in _VISOR_STUDIO:
        return [Sentencia(f"// %{n.rutina} omitido: macro del visor de SAS Studio sin efecto en "
                          "Qlik", n.evidence, "reemplazado")]
    args = ", ".join(
        (f"{k}=" if not k.startswith("_") else "")
        + plantilla_texto(_texto_plantilla(v) if isinstance(v, m.Plantilla) else "")
        for k, v in n.argumentos)
    return [Sentencia(f"// Pendiente: P-MACRO-EXTERNA — %{n.rutina}({args}) no está definida",
                      n.evidence, "pendiente", "P-MACRO-EXTERNA",
                      f"la macro %{n.rutina} no está en el proyecto ni en --externos",
                      f"%{n.rutina}({args})", f"aporte la biblioteca que define %{n.rutina}")]


def traducir_nodo(n: m.Nodo, ctx: Contexto, datos) -> list[Sentencia]:
    """Sentencias de un nodo. `datos(ids, evidencia)` emite un `PasoDatos`."""
    def bloque(b: m.Bloque, c: Contexto) -> list[Sentencia]:
        return traducir_bloque(b, c, datos)

    if isinstance(n, m.Bloque):
        return bloque(n, ctx)
    if isinstance(n, m.AsignarVar):
        return _asignar(n, ctx)
    if isinstance(n, m.VarDesdeDatos):
        return _desde_datos(n, ctx)
    if isinstance(n, m.Si):
        return _si(n, ctx, bloque)
    if isinstance(n, m.Repetir):
        return _repetir(n, ctx, bloque)
    if isinstance(n, m.RepetirMientras):
        return _mientras(n, ctx, bloque)
    if isinstance(n, m.PasoDatos):
        return datos(n.operadores, n.evidence)
    if isinstance(n, m.SqlMotor):
        return _sql_motor(n, ctx)
    if isinstance(n, m.Llamar):
        return _llamar(n, ctx)
    if isinstance(n, m.Incluir):
        return _incluir(n, ctx)
    if isinstance(n, (m.ComandoSistema, m.Notificar)):
        accion = "comando del sistema" if isinstance(n, m.ComandoSistema) else "correo"
        return [_pend(ctx, n, "Q-SIN-EJECUCION-SO", f"{accion}: Qlik Cloud no ejecuta comandos del "
                           "sistema ni envía correo desde el script; use una Automation")]
    if isinstance(n, m.Transferir):
        return [Sentencia("// SAS/CONNECT aplanado: los datos ya están en el mismo motor",
                          n.evidence, "reemplazado")]
    if isinstance(n, m.Abortar):
        return [Sentencia(f"TRACE {n.motivo or 'aborto'};", n.evidence),
                Sentencia("EXIT SCRIPT;", n.evidence)]
    if isinstance(n, m.Configuracion):
        return []
    if isinstance(n, m.EjecucionDinamica):
        return [_pend(ctx, n, "Q-CALL-EXECUTE", "CALL EXECUTE genera código SAS; no hay "
                           "equivalente demostrado")]
    return [_pend(ctx, n, getattr(n, "codigo", "Q-NODO-SIN-REGLA"), getattr(n, "motivo", ""),
                       getattr(n, "texto", ""))]


def traducir_bloque(b: m.Bloque, ctx: Contexto, datos) -> list[Sentencia]:
    salida: list[Sentencia] = []
    for nodo in b.cuerpo:
        salida += traducir_nodo(nodo, ctx, datos)
    return salida


__all__ = ["traducir_bloque", "traducir_nodo"]
_ = (Evidence, Operator)
