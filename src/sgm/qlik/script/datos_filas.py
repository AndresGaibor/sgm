"""DATA step con BY y estado entre filas (`stateful_row`) y `PROC TRANSPOSE` (`pivot`).

Por grupo (`peek.md`, `previous.md`, `rowno.md`, `resident.md`): la tabla se ordena por las
variables BY y una sola carga calcula el valor de cada variable fila a fila.

- `FIRST.v` -> `If(RowNo() = 1 or [v] <> Previous([v]), 1, 0)`.
- `LAST.v`  -> el mismo cálculo en una pasada previa con el orden invertido (guarda `_last_v`).
- `RETAIN x ini` -> el valor previo es `If(RowNo() = 1, ini, Peek('x'))`.
- `x + e`   -> `RangeSum(<valor actual de x>, e)`; `IF c THEN x = e` -> `If(c, e, <valor actual>)`.

Transponer (`generic.md`, `crosstable.md`): ancho→largo con `CrossTable`; largo→ancho con `Generic`
y el bucle documentado que une las tablas genéricas a una tabla base.
"""

from __future__ import annotations

from sgm.ir.models import Operator
from sgm.qlik.expresiones import render
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.datos_transformar import _unir_estado, _ya_ordenada
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.sentencias import cargar_residente, lista_campos


def _cambio(claves: list[str], hasta: int | None = None) -> str:
    tomadas = claves if hasta is None else claves[: hasta + 1]
    return "RowNo() = 1 or " + " or ".join(f"[{c}] <> Previous([{c}])" for c in tomadas)


def _usa_last(programa: list[dict]) -> bool:
    return any("last." in str(v).lower() for p in programa for v in p.values())


def por_grupo(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entrada = ctx.entrada_o_fuente(op)
    if entrada is None:
        return [ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", "stateful_row sin tabla de entrada")]
    claves = [ctx.grafias(str(b)) for b in op.params.get("by", [])]
    programa = op.params.get("programa", [])
    previos = ctx.campos.get(entrada)
    desconocido = previos is None
    previos = previos or []
    sentencias: list[Sentencia] = []
    origen = entrada
    ev = ctx.evidencia(op)
    if claves and not _ya_ordenada(op, ctx, claves):
        ordenada = ctx.temporal()
        sentencias.append(Sentencia(cargar_residente(ordenada, origen, "*",
                                                     ordenar=[f"[{c}]" for c in claves]), ev))
        origen = ordenada
    ultimas: dict[str, str] = {}
    if claves and _usa_last(programa):
        inversa, devuelta = ctx.temporal(), ctx.temporal()
        marcas = ", ".join(
            f"If({_cambio(claves, i)}, 1, 0) AS [_last_{c}]" for i, c in enumerate(claves))
        sentencias.append(Sentencia(cargar_residente(
            inversa, origen, f"*, {marcas}", ordenar=[f"[{c}] DESC" for c in claves]), ev))
        sentencias.append(Sentencia(cargar_residente(
            devuelta, inversa, "*", ordenar=[f"[{c}]" for c in claves]), ev))
        sentencias.append(Sentencia(f"DROP TABLE [{inversa}];"))
        if origen != entrada:
            sentencias.append(Sentencia(f"DROP TABLE [{origen}];"))
        origen = devuelta
        ultimas = {c.casefold(): f"[_last_{c}]" for c in claves}
    valores: dict[str, str] = {}
    objetivos: list[str] = []
    filtros: list[str] = []
    estado, motivos = "soportado", []

    def banderas(tabla: str, nombre: str) -> str:
        i = next((k for k, c in enumerate(claves) if c.casefold() == nombre.casefold()), None)
        if i is None:
            raise ValueError(f"{tabla}.{nombre} no es una variable BY")
        if tabla == "first":
            return f"If({_cambio(claves, i)}, 1, 0)"
        return f"{ultimas[nombre.casefold()]}"

    def traducir(texto: str):
        return render(texto, "script", ctx.tipos(op), valores=valores, banderas=banderas,
                      columna=lambda t, n: ctx.campo(t, n, entrada),
                      formatos={f.nombre: f for f in ctx.plan.formatos})

    for paso in programa:
        tipo = paso["op"]
        if tipo == "retain":
            for nombre in paso["names"]:
                nombre = ctx.grafias(nombre)
                inicial = paso.get("valor") or "0"
                valores[nombre] = f"If(RowNo() = 1, {inicial}, Peek('{nombre}'))"
                if nombre not in objetivos:
                    objetivos.append(nombre)
            continue
        destino = ctx.grafias(paso.get("target", ""))
        if tipo == "filtra":
            res = traducir(paso["cond"])
            if res.texto is None:
                return [ctx.pendiente(op, res.codigos[0], "; ".join(res.notas))]
            filtros.append(res.texto)  # `IF cond;` conserva las filas donde se cumple
            estado = _unir_estado(estado, res.estado)
            continue
        expr = traducir(paso.get("expr", ""))
        if expr.texto is None:
            return [ctx.pendiente(op, expr.codigos[0], "; ".join(expr.notas))]
        actual = valores.get(destino, f"[{destino}]" if destino in previos else "Null()")
        if tipo == "asigna":
            nuevo = expr.texto
        elif tipo == "si":
            cond = traducir(paso["cond"])
            if cond.texto is None:
                return [ctx.pendiente(op, cond.codigos[0], "; ".join(cond.notas))]
            nuevo = f"If({cond.texto}, {expr.texto}, {actual})"
        else:  # suma: `x + e` empieza en 0 y no cuenta el faltante de `e` (lestmtsref, p. 360)
            base = actual if destino in valores or destino in previos else "0"
            nuevo = f"RangeSum({base}, {expr.texto})"
        valores[destino] = nuevo
        if destino not in objetivos:
            objetivos.append(destino)
        estado = _unir_estado(estado, expr.estado)
        motivos.extend(expr.notas)
    lista = [f"{valores[c]} AS [{c}]" if c in objetivos else f"[{c}]" for c in previos]
    lista += [f"{valores[c]} AS [{c}]" for c in objetivos if c not in previos]
    if desconocido:
        lista.insert(0, "*")
        estado = _unir_estado(estado, "parcial")
        motivos.append("Q-ESQUEMA-DESCONOCIDO: no se conocen las columnas de entrada; asignar a "
                       "una columna existente duplicaría el campo")
    salida = ctx.tabla_salida(op)
    donde = " and ".join(f"({f})" for f in filtros) or None
    if filtros and any("Peek" in v for v in valores.values()):
        estado = _unir_estado(estado, "parcial")
        motivos.append("Q-FILTRO-CON-ESTADO: SAS actualiza el estado también en las filas que "
                       "descarta; Peek solo ve las que se cargan")
    sentencias.append(Sentencia(
        cargar_residente(salida, origen, ", ".join(lista), donde=donde), ev, estado,
        None if estado == "soportado" else "Q-ESTADO-ENTRE-FILAS", "; ".join(motivos) or None))
    ctx.registrar(op, salida, None if desconocido else list(dict.fromkeys([*previos, *objetivos])))
    if origen != entrada:
        sentencias.append(Sentencia(f"DROP TABLE [{origen}];"))
    return sentencias + ctx.consumir(entrada)


def estado_suelto(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """`stateful_row` que el lowering no pudo agrupar (`LAG`, `RETAIN` sin BY, suma suelta)."""
    if op.params.get("reason") == "by_group":
        return por_grupo(op, ctx)
    codigo = str(op.params.get("codigo") or "Q-ESTADO-ENTRE-FILAS-SUELTO")
    motivo = "; ".join(op.notes) or "estado entre filas fuera de un DATA step con BY modelado"
    return [ctx.pendiente(op, codigo, motivo, str(op.params.get("text") or "") or None)]


def transponer(op: Operator, ctx: Contexto) -> list[Sentencia]:
    if not op.params.get("modelado"):
        return [ctx.pendiente(op, "Q-TRANSPOSE-OPCIONES",
                              "PROC TRANSPOSE con COPY, IDLABEL, LET, DELIMITER= o SUFFIX=")]
    previas: list[Sentencia] = []
    entrada = ctx.entrada_o_fuente(op, previas)
    if entrada is None:
        return [ctx.pendiente(op, "Q-OPERADOR-SIN-ENTRADA", "pivot sin tabla de entrada")]
    ev = ctx.evidencia(op)
    por = [ctx.grafias(c) for c in op.params.get("by_cols", [])]
    variables = [ctx.grafias(c) for c in op.params.get("var_cols", [])]
    salida = ctx.tabla_salida(op)
    if op.params.get("direccion") == "ancho_a_largo":
        if not variables:
            return [ctx.pendiente(op, "Q-TRANSPOSE-SIN-VAR",
                                  "sin VAR se transponen todas las numéricas: faltan las columnas")]
        nombre = ctx.grafias(str(op.params.get("name") or "_NAME_"))
        campos = lista_campos([*por, *variables])
        texto = (f"[{salida}]:\nCrossTable([{nombre}], [COL1], {len(por)})\nLOAD {campos}\n"
                 f"RESIDENT [{entrada}];")
        ctx.registrar(op, salida, [*por, nombre, "COL1"])
        return previas + [Sentencia(texto, ev)] + ctx.consumir(entrada)
    ident, valores = ctx.grafias(str(op.params.get("id_col"))), variables
    if len(valores) != 1:
        return [ctx.pendiente(op, "Q-TRANSPOSE-VARIAS-VAR",
                              "largo→ancho con varias variables: sin equivalente directo")]
    prefijo = op.params.get("prefix") or ""
    generica = ctx.temporal()
    nombre_id = f"'{prefijo}' & [{ident}] AS [{ident}]" if prefijo else f"[{ident}]"
    cabecera = Sentencia(
        f"[{generica}]:\nGeneric\nLOAD {lista_campos(por)}, {nombre_id}, [{valores[0]}]\n"
        f"RESIDENT [{entrada}];", ev, "parcial", "Q-TRANSPOSE-ID-DINAMICO",
        "las columnas de salida salen de los valores de ID en tiempo de ejecución")
    base = cargar_residente(salida, entrada, lista_campos(por), distinto=True)
    bucle = (
        "FOR i = NoOfTables() - 1 TO 0 STEP -1\n"
        "  LET vTabla = TableName($(i));\n"
        f"  IF WildMatch('$(vTabla)', '{generica}.*') > 0 THEN\n"
        f"    LEFT JOIN ([{salida}]) LOAD * RESIDENT [$(vTabla)];\n"
        "    DROP TABLE [$(vTabla)];\n"
        "  END IF\n"
        "NEXT i"
    )
    ctx.registrar(op, salida, None)
    return previas + [cabecera, Sentencia(base, ev), Sentencia(bucle, ev)] + ctx.consumir(entrada)
