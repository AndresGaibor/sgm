"""Uniones y agregados a sentencias Qlik (`join.md`, `resident.md`, funciones de agregación).

Qlik une por **todos** los campos con el mismo nombre (`join.md`): antes de unir se renombran los
campos comunes que no son clave a `<campo>_<alias>` y la clave de la derecha toma el nombre de la
izquierda. SAS empareja faltante con faltante en un `MERGE` y Qlik no une NULL: la unión queda
`parcial` con `Q-JOIN-FALTANTES`.
"""

from __future__ import annotations

import re

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.datos_transformar import _unir_estado
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.sentencias import cargar_residente, lista_campos

_TIPOS = {"inner": "INNER JOIN", "left": "LEFT JOIN", "right": "RIGHT JOIN",
          "full": "OUTER JOIN", "cross": "JOIN"}
_AGREGADOS = {"sum": "Sum", "avg": "Avg", "mean": "Avg", "min": "Min", "max": "Max",
              "std": "Stdev", "stddev": "Stdev", "count": "Count"}
_LLAMADA = re.compile(r"(?is)^\s*(\w+)\s*\((.*)\)\s*$")
_CALIFICADO = re.compile(r"^(?:(\w+)\.)?(\w+)$")
_MOTIVO_FALTANTES = ("Q-JOIN-FALTANTES: SAS empareja faltante con faltante; Qlik no une NULL "
                     "(join.md, null-value-handling.md)")


def _par(texto: str) -> tuple[str | None, str]:
    m = _CALIFICADO.match(texto.strip())
    return (m.group(1), m.group(2)) if m else (None, texto.strip())


def _alias(tabla: str) -> str:
    return tabla.split(".")[-1].casefold()


def _lista_derecha(campos_i: list[str] | None, campos_d: list[str] | None,
                   clave_der: dict[str, str], alias_d: str,
                   renombre_claves: list[tuple[str, str]],
                   ) -> tuple[str, dict[tuple[str, str], str], list[str]]:
    """Campos de la derecha con sus renombres: la clave toma el nombre de la izquierda y los
    comunes que no son clave pasan a `<campo>_<alias>` (`join.md`)."""
    if campos_d is None:  # `*` más la clave con el nombre de la izquierda (`load-statement.md`)
        lista = ", ".join(["*", *[f"[{d}] AS [{i}]" for d, i in renombre_claves]])
        return lista, {}, [
            "Q-JOIN-CAMPOS-COMUNES: no se conocen las columnas de la derecha; un campo "
            "común que no es clave se uniría por error"]
    motivos = []
    comunes = {c.casefold() for c in campos_i} if campos_i is not None else set()
    if campos_i is None:
        motivos.append("Q-JOIN-CAMPOS-COMUNES: no se conocen las columnas de la izquierda; "
                       "un campo común que no es clave se uniría por error")
    renombres: dict[tuple[str, str], str] = {}
    partes = []
    for c in campos_d:
        if c.casefold() in clave_der:
            partes.append(f"[{c}] AS [{clave_der[c.casefold()]}]")
        elif c.casefold() in comunes:
            nuevo = f"{c}_{alias_d}"
            partes.append(f"[{c}] AS [{nuevo}]")
            renombres[(alias_d, c.casefold())] = nuevo
        else:
            partes.append(f"[{c}]")
    return ", ".join(partes), renombres, motivos


def unir(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """Una cadena de OUTER/INNER/... JOIN: la primera fuente se carga y cada siguiente se une a ella
    (un MERGE de N conjuntos da N-1 uniones sobre la misma tabla de salida)."""
    entradas = ctx.entradas(op)
    if len(entradas) < 2:
        return [ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", "join sin dos tablas de entrada")]
    izq = entradas[0]
    tipo = str(op.params.get("join_type") or "inner")
    condicion = op.params.get("condition")
    if tipo not in _TIPOS or (condicion and tipo != "inner"):
        return [ctx.pendiente(op, "Q-JOIN-NO-EQUI",
                              f"JOIN {tipo} con condición que no es de igualdad: solo INNER se "
                              "traduce (producto cartesiano más filtro)")]
    pares = [(_par(a), _par(b)) for a, b in op.params.get("keys") or []]
    if not pares:
        pares = [((None, str(c)), (None, str(c))) for c in op.params.get("by", [])]
    alias_i = (pares[0][0][0] if pares and pares[0][0][0] else _alias(izq)).casefold()
    clave_der = {b[1].casefold(): ctx.grafias(a[1]) for a, b in pares}
    renombre_claves = [(ctx.grafias(b[1]), ctx.grafias(a[1])) for a, b in pares
                       if a[1].casefold() != b[1].casefold()]
    salida = ctx.tabla_salida(op)
    campos_i = ctx.campos.get(izq)
    ctx.cualificados[salida] = {**ctx.cualificados.get(izq, {})}
    ctx.cualificados[salida].update({(alias_i, c.casefold()): c for c in (campos_i or [])})
    lista_i = lista_campos(campos_i) if campos_i else "*"
    sentencias = [Sentencia(cargar_residente(salida, izq, lista_i), ctx.evidencia(op))]
    union = campos_i
    for der in entradas[1:]:
        campos_d = ctx.campos.get(der)
        alias_d = (pares[0][1][0] if pares and pares[0][1][0] else _alias(der)).casefold()
        lista_d, renombres, extra = _lista_derecha(
            union, campos_d, clave_der, alias_d, renombre_claves)
        ctx.cualificados[salida].update(renombres)
        residente = cargar_residente(None, der, lista_d, unir=(_TIPOS[tipo], salida))
        sentencias.append(Sentencia(residente, ctx.evidencia(op), "parcial", "Q-JOIN-FALTANTES",
                                    "; ".join([_MOTIVO_FALTANTES, *extra])))
        union = None if union is None or campos_d is None else list(dict.fromkeys(
            [*union, *[renombres.get((alias_d, c.casefold()), clave_der.get(c.casefold(), c))
                       for c in campos_d]]))
    ctx.registrar(op, salida, union)
    if condicion:
        res = ctx.traducir(op, str(condicion), salida)
        if res.texto is None:
            return [ctx.pendiente(op, res.codigos[0], "; ".join(res.notas))]
        filtrada = ctx.temporal()
        sentencias.append(Sentencia(cargar_residente(filtrada, salida, "*", donde=res.texto),
                                    ctx.evidencia(op), _unir_estado("parcial", res.estado)))
        sentencias.append(Sentencia(f"DROP TABLE [{salida}];"))
        ctx.registrar(op, filtrada, union)
        ctx.cualificados[filtrada] = ctx.cualificados[salida]
    return sentencias + [s for e in entradas for s in ctx.consumir(e)]


def _agregado(op: Operator, ctx: Contexto, entrada: str, texto: str) -> tuple[str | None, str, str]:
    """(expresión Qlik, estado, motivo) de una función de agregación SAS/SQL."""
    m = _LLAMADA.match(texto)
    if not m or m.group(1).lower() not in _AGREGADOS:
        res = ctx.traducir(op, texto, entrada)
        return res.texto, res.estado, "; ".join(res.notas)
    nombre, arg = _AGREGADOS[m.group(1).lower()], m.group(2).strip()
    if arg == "*":
        return "Sum(1)", "soportado", ""
    distinto = re.match(r"(?is)^distinct\s+(.*)$", arg)
    res = ctx.traducir(op, distinto.group(1) if distinto else arg, entrada)
    if res.texto is None:
        return None, "pendiente", "; ".join(res.notas)
    return (f"{nombre}(DISTINCT {res.texto})" if distinto else f"{nombre}({res.texto})",
            res.estado, "; ".join(res.notas))


def agregar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entradas = ctx.entradas(op)
    if not entradas:
        return [ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", "aggregate sin tabla de entrada")]
    entrada = entradas[0]
    claves = [ctx.grafias(str(g)) for g in op.params.get("group_by", [])]
    campos, nombres_finales, estado, motivos = [], [], "soportado", []
    por_omision = [{"expression": c, "alias": c} for c in claves]
    salidas_grupo = op.params.get("group_outputs") or por_omision
    for salida_g in salidas_grupo:
        res = ctx.traducir(op, str(salida_g["expression"]), entrada, valor=True)
        alias = ctx.grafias(str(salida_g.get("alias") or salida_g["expression"]))
        if res.texto is None:
            return [ctx.pendiente(op, res.codigos[0], "; ".join(res.notas))]
        campos.append(f"{res.texto} AS [{alias}]")
        nombres_finales.append(alias)
    for agg in op.params.get("aggregations", []):
        texto, est, motivo = _agregado(op, ctx, entrada, str(agg["expression"]))
        if texto is None:
            return [ctx.pendiente(op, "Q-AGREGADO-SIN-EQUIVALENTE",
                                  motivo or str(agg["expression"]))]
        alias = ctx.grafias(str(agg.get("alias") or agg["expression"]))
        campos.append(f"{texto} AS [{alias}]")
        nombres_finales.append(alias)
        estado = _unir_estado(estado, est if est != "pendiente" else "parcial")
        if motivo:
            motivos.append(motivo)
    por = [ctx.traducir(op, g, entrada).texto or f"[{g}]" for g in claves]
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, nombres_finales)
    previas: list[Sentencia] = []
    origen = entrada
    if not por:  # un agregado de toda la tabla: Qlik exige GROUP BY, se agrupa por una constante
        origen = ctx.temporal()
        previas = [Sentencia(cargar_residente(origen, entrada, "*, 1 AS [_grupo]"))]
        por = ["[_grupo]"]
    sentencias = previas + [Sentencia(
        cargar_residente(salida, origen, ", ".join(campos), agrupar=por),
        ctx.evidencia(op), estado, None, "; ".join(motivos) or None)]
    if origen != entrada:
        sentencias.append(Sentencia(f"DROP TABLE [{origen}];"))
    return sentencias + ctx.consumir(entrada)
