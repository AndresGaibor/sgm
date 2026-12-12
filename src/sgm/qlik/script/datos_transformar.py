"""Transformaciones de una sola tabla a sentencias Qlik: filtro, columnas, orden y unión.

Cada una carga la tabla de entrada con `RESIDENT` y crea una tabla nueva (`resident.md`,
`load-statement.md`). La expresión pasa por `sgm.qlik.expresiones.render`: si no tiene equivalente,
la sentencia queda como pendiente con su código.
"""

from __future__ import annotations

import re

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.sentencias import cargar_residente, lista_campos

_ESTADO = {"soportado": 0, "parcial": 1, "pendiente": 2}


def _unir_estado(a: str, b: str) -> str:
    return a if _ESTADO[a] >= _ESTADO[b] else b


def _entrada(op: Operator, ctx: Contexto) -> str | None:
    entradas = ctx.entradas(op)
    return entradas[0] if entradas else None


def _sin_entrada(op: Operator, ctx: Contexto) -> list[Sentencia]:
    return [ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", f"{op.kind} no tiene tabla de entrada")]


def _banderas_in(op: Operator, ctx: Contexto) -> set[str]:
    """Nombres `in=` de las lecturas que alimentan (aguas arriba) a `op`."""
    vistos, pila, banderas = set(), [op.id], set()
    while pila:
        actual = pila.pop()
        if actual in vistos or actual not in ctx.plan.graph:
            continue
        vistos.add(actual)
        nombre = ctx.plan.graph.operator(actual).params.get("in")
        if nombre:
            banderas.add(str(nombre).casefold())
        pila.extend(src for src, _ in ctx.preds[actual])
    return banderas


def _filtro_de_banderas(op: Operator, ctx: Contexto, entrada: str) -> list[Sentencia] | None:
    """`if ia and ib` sobre un MERGE: ya lo cumple el INNER JOIN; cualquier otra combinación de
    banderas `in=` no tiene equivalente directo."""
    banderas = _banderas_in(op, ctx)
    texto = str(op.params.get("expression") or "")
    usadas = {w.casefold() for w in re.findall(r"[A-Za-z_]\w*", texto)} & banderas
    if not usadas:
        return None
    solo_y = re.fullmatch(r"\s*\(?\s*\w+(\s+and\s+\w+)*\s*\)?\s*", texto, re.I)
    union_interna = any(
        ctx.plan.graph.operator(src).kind == "join"
        and ctx.plan.graph.operator(src).params.get("join_type") == "inner"
        for src, _ in ctx.preds[op.id] if src in ctx.plan.graph
    )
    if solo_y and union_interna:
        ctx.enlazar(op, entrada)
        return []
    return [ctx.pendiente(op, "Q-IN-FLAG-SIN-EQUIVALENTE",
                          "la condición usa banderas IN= de un MERGE que Qlik no conserva")]


def filtrar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        return _sin_entrada(op, ctx)
    banderas = _filtro_de_banderas(op, ctx, entrada)
    if banderas is not None:
        return banderas
    resultado = ctx.traducir(op, str(op.params.get("expression") or ""), entrada)
    if resultado.texto is None:
        return [ctx.pendiente(op, resultado.codigos[0], "; ".join(resultado.notas))]
    salida = ctx.tabla_salida(op)
    texto = cargar_residente(salida, entrada, "*", donde=resultado.texto)
    sentencias = [Sentencia(texto, ctx.evidencia(op), resultado.estado,
                            resultado.codigos[0] if resultado.codigos else None,
                            "; ".join(resultado.notas) or None)]
    ctx.registrar(op, salida, ctx.campos.get(entrada))
    ctx.cualificados[salida] = ctx.cualificados.get(entrada, {})
    return sentencias + ctx.consumir(entrada)


def _asignacion(op: Operator, ctx: Contexto, entrada: str, a: dict) -> tuple[str, str, str, str]:
    """(campo, expresión Qlik, estado, motivo) de una asignación del `derive`."""
    objetivo = ctx.grafias(str(a["target"]))
    resultado = ctx.traducir(op, str(a.get("expression") or ""), entrada)
    if resultado.texto is None:
        return objetivo, "", "pendiente", f"{resultado.codigos[0]}: {'; '.join(resultado.notas)}"
    texto, estado = resultado.texto, resultado.estado
    motivo = "; ".join(resultado.notas)
    condicional = a.get("conditional")
    if condicional:
        cond = ctx.traducir(op, str(condicional.get("condition") or ""), entrada)
        otro = condicional.get("otherwise")
        resto = ctx.traducir(op, str(otro), entrada) if otro else None
        if cond.texto is None or (resto is not None and resto.texto is None):
            codigo = (cond if cond.texto is None else resto).codigos[0]
            return objetivo, "", "pendiente", f"{codigo}: condición o valor sin traducción"
        alterno = resto.texto if resto is not None else (
            f"[{objetivo}]" if objetivo in (ctx.campos.get(entrada) or []) else "Null()")
        texto = f"If({cond.texto}, {texto}, {alterno})"
        extra = _unir_estado(cond.estado, resto.estado if resto else "soportado")
        estado = _unir_estado(estado, extra)
    return objetivo, texto, estado, motivo


def _generar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """DATA step sin `SET`: una sola fila con las variables asignadas (`AUTOGENERATE 1`)."""
    lista, campos, estado, motivos = [], [], "soportado", []
    for a in op.params.get("assignments", []):
        objetivo, texto, est, motivo = _asignacion(op, ctx, "", a)
        if est == "pendiente":
            return [ctx.pendiente(op, motivo.split(":")[0], motivo)]
        lista.append(f"{texto} AS [{objetivo}]")
        campos.append(objetivo)
        estado = _unir_estado(estado, est)
        if motivo:
            motivos.append(motivo)
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, campos)
    return [Sentencia(f"[{salida}]:\nNoConcatenate\nLOAD {', '.join(lista)}\nAUTOGENERATE 1;",
                      ctx.evidencia(op), estado, None, "; ".join(motivos) or None)]


def derivar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        if op.params.get("assignments") and not ctx.preds[op.id]:
            return _generar(op, ctx)
        if not op.params.get("assignments") and not ctx.preds[op.id]:
            return []  # un DATA step sin entrada ni asignaciones (`data _null_; format …`)
        return _sin_entrada(op, ctx)
    if not op.params.get("assignments"):  # sin columnas que calcular: la misma tabla
        ctx.enlazar(op, entrada)
        return []
    agrega = op.params.get("modo") == "agrega"
    previos = ctx.campos.get(entrada)
    campos_nuevos: list[str] = []
    expresiones: dict[str, str] = {}
    estado, motivos = "soportado", []
    fallidas: list[Sentencia] = []
    for a in op.params.get("assignments", []):
        if a.get("target") == "*" or str(a.get("expression", "")).endswith(".*"):
            expresiones["*"] = "*"
            continue
        objetivo, texto, est, motivo = _asignacion(op, ctx, entrada, a)
        if est == "pendiente":
            if not agrega:  # un SELECT define todas sus columnas: sin una no hay tabla fiable
                return [ctx.pendiente(op, motivo.split(":")[0], motivo)]
            # En un DATA step la columna que falla queda fuera y la tabla sigue su curso.
            fallidas.append(ctx.pendiente(op, motivo.split(":")[0],
                                          f"{objetivo}: {motivo}", str(a.get("expression") or "")))
            estado = _unir_estado(estado, "parcial")
            continue
        estado, _ = _unir_estado(estado, est), None
        if motivo:
            motivos.append(motivo)
        expresiones[objetivo] = f"{texto} AS [{objetivo}]"
        campos_nuevos.append(objetivo)
    if fallidas and not expresiones:  # ninguna asignación se tradujo: la tabla no cambia
        ctx.enlazar(op, entrada)
        return fallidas
    todas = "*" in expresiones
    propias = [e for k, e in expresiones.items() if k != "*"]
    campos_finales: list[str] | None
    if todas or (agrega and previos is None):
        lista = ["*", *propias]
        campos_finales = None
        if agrega and previos is None and campos_nuevos:
            estado = _unir_estado(estado, "parcial")
            motivos.append("Q-ESQUEMA-DESCONOCIDO: no se conocen las columnas de entrada; una "
                           "asignación a una columna existente duplicaría el campo")
    elif agrega and previos is not None:
        lista = [expresiones.pop(c, f"[{c}]") for c in previos]
        lista += list(expresiones.values())
        campos_finales = list(dict.fromkeys([*previos, *campos_nuevos]))
    else:
        lista = list(expresiones.values())
        campos_finales = list(campos_nuevos)
    salida = ctx.tabla_salida(op)
    texto = cargar_residente(salida, entrada, ", ".join(lista) if lista else "*")
    codigo = "Q-ESQUEMA-DESCONOCIDO" if estado == "parcial" and previos is None and agrega else None
    if fallidas and codigo is None:
        codigo = "Q-ASIGNACION-PENDIENTE"
        motivos.append("alguna columna asignada quedó fuera: ver los pendientes de arriba")
    sentencias = [*fallidas,
                  Sentencia(texto, ctx.evidencia(op), estado, codigo, "; ".join(motivos) or None)]
    ctx.registrar(op, salida, campos_finales)
    return sentencias + ctx.consumir(entrada)


def seleccionar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        return _sin_entrada(op, ctx)
    nombres = [ctx.grafias(str(n)) for n in op.params.get("names", [])]
    previos = ctx.campos.get(entrada)
    if op.params.get("mode") == "drop":
        if previos is None:
            return [ctx.pendiente(op, "Q-ESQUEMA-DESCONOCIDO",
                                  "DROP de columnas sin conocer las columnas de la tabla")]
        quitar = {n.casefold() for n in nombres}
        nombres = [c for c in previos if c.casefold() not in quitar]
    salida = ctx.tabla_salida(op)
    texto = cargar_residente(salida, entrada, lista_campos(nombres))
    ctx.registrar(op, salida, nombres)
    return [Sentencia(texto, ctx.evidencia(op))] + ctx.consumir(entrada)


def renombrar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        return _sin_entrada(op, ctx)
    previos = ctx.campos.get(entrada)
    if previos is None:
        return [ctx.pendiente(op, "Q-ESQUEMA-DESCONOCIDO",
                              "RENAME sin conocer las columnas de la tabla")]
    cambios = {str(v).casefold(): ctx.grafias(str(n)) for v, n in op.params.get("pairs", [])}
    nuevos = [cambios.get(c.casefold(), c) for c in previos]
    lista = [f"[{c}] AS [{cambios[c.casefold()]}]" if c.casefold() in cambios else f"[{c}]"
             for c in previos]
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, nuevos)
    return [Sentencia(cargar_residente(salida, entrada, ", ".join(lista)), ctx.evidencia(op))
            ] + ctx.consumir(entrada)


def ordenar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        return _sin_entrada(op, ctx)
    claves = [ctx.grafias(str(b)) for b in op.params.get("by", [])]
    desc = op.params.get("descending") or [False] * len(claves)
    orden = [f"[{c}]{' DESC' if d else ''}" for c, d in zip(claves, desc, strict=False)]
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, ctx.campos.get(entrada))
    ctx.cualificados[salida] = ctx.cualificados.get(entrada, {})
    return [Sentencia(cargar_residente(salida, entrada, "*", ordenar=orden), ctx.evidencia(op))
            ] + ctx.consumir(entrada)


def _ya_ordenada(op: Operator, ctx: Contexto, claves: list[str]) -> bool:
    """True si el productor es un `sort` cuyas claves empiezan por las de la deduplicación."""
    for src, _ in ctx.preds[op.id]:
        if src in ctx.plan.graph:
            previo = ctx.plan.graph.operator(src)
            orden = [str(b).casefold() for b in previo.params.get("by", [])]
            if previo.kind == "sort" and orden[: len(claves)] == [c.casefold() for c in claves]:
                return True
    return False


def deduplicar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = _entrada(op, ctx)
    if entrada is None:
        return _sin_entrada(op, ctx)
    if op.params.get("keep") == "last":
        return [ctx.pendiente(op, "Q-DEDUP-ULTIMA", "conservar la última fila por clave no tiene "
                              "equivalente demostrado: el orden dentro de la clave no es estable")]
    claves = [ctx.grafias(str(b)) for b in op.params.get("by", [])]
    campos = ctx.campos.get(entrada)
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, campos)
    if "sql" in (op.origin or "") or (campos and {c.casefold() for c in campos}
                                      == {c.casefold() for c in claves}):
        texto = cargar_residente(salida, entrada, "*", distinto=True)
        return [Sentencia(texto, ctx.evidencia(op))] + ctx.consumir(entrada)
    orden = ", ".join(f"[{c}]" for c in claves)
    compara = " or ".join(f"[{c}] <> Previous([{c}])" for c in claves)
    if _ya_ordenada(op, ctx, claves):
        texto = cargar_residente(salida, entrada, "*", donde=f"RowNo() = 1 or {compara}")
        return [Sentencia(texto, ctx.evidencia(op))] + ctx.consumir(entrada)
    ordenada = ctx.temporal()
    paso1 = cargar_residente(ordenada, entrada, "*", ordenar=[f"[{c}]" for c in claves])
    paso2 = cargar_residente(salida, ordenada, "*", donde=f"RowNo() = 1 or {compara}")
    return [
        Sentencia(paso1, ctx.evidencia(op), "parcial", "Q-DEDUP-ORDEN",
                  f"NODUPKEY conserva la primera fila por {orden} tras ordenar"),
        Sentencia(paso2, ctx.evidencia(op)),
        Sentencia(f"DROP TABLE [{ordenada}];"),
    ] + ctx.consumir(entrada)


def unir_filas(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entradas = ctx.entradas(op)
    if len(entradas) < 2:
        return _sin_entrada(op, ctx)
    if op.params.get("op"):
        return [ctx.pendiente(op, "Q-CONJUNTO-EXCEPT-INTERSECT",
                              f"{str(op.params['op']).upper()} no tiene equivalente directo")]
    primera = entradas[0]
    salida = ctx.tabla_salida(op)
    ctx.registrar(op, salida, ctx.campos.get(primera))
    sentencias = [Sentencia(cargar_residente(salida, primera, "*"), ctx.evidencia(op))]
    for otra in entradas[1:]:
        sentencias.append(Sentencia(cargar_residente(None, otra, "*", unir=("CONCATENATE", salida)),
                                    ctx.evidencia(op)))
    if not op.params.get("all", True):
        extra = ctx.temporal()
        sentencias.append(Sentencia(cargar_residente(extra, salida, "*", distinto=True)))
        sentencias.append(Sentencia(f"DROP TABLE [{salida}];"))
        ctx.registrar(op, extra, ctx.campos.get(primera))
    for tabla in entradas:
        sentencias += ctx.consumir(tabla)
    return sentencias
