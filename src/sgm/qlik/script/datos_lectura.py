"""Operadores de entrada y salida a sentencias Qlik: lecturas, escrituras y SQL del motor.

`read` de un motor lleva `LIB CONNECT` y `SQL` (`connect.md`, `sql.md`); `read_file` y `write_file`
usan los formatos de `load-statement.md` y `store.md` (`STORE` no escribe xlsx: se guarda como CSV
con el código `Q-EXCEL-COMO-CSV`); `write` es un `STORE` a QVD (`qvd.md`).
"""

from __future__ import annotations

import re

from sgm.ir.models import Operator
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia
from sgm.qlik.script.nombres import literal, tabla_de_dataset
from sgm.qlik.script.plantillas import plantilla_texto
from sgm.qlik.script.sentencias import cargar_residente

_RUTA = re.compile(r"^\s*(['\"])(.*)\1\s*$", re.DOTALL)
_CSV = {"csv", "dlm", "tab", "txt"}
_EXCEL = {"xlsx", "excelcs", "excel", "xls"}


def _ruta(texto: str | None, ctx: Contexto | None = None) -> str:
    """Ruta de un `datafile=`/`outfile=` para Qlik: `$(vRuta_ARCHIVOS)/<archivo>`.

    Qlik Cloud no lee rutas del sistema de archivos de SAS: se conserva el nombre del archivo y
    la carpeta pasa a la variable `vRuta_ARCHIVOS` (un `lib://espacio:conexion/carpeta`)."""
    m = _RUTA.match(texto or "")
    original = plantilla_texto(m.group(2) if m else (texto or "").strip())
    archivo = re.split(r"[\\/]", original)[-1]
    if archivo == original or original.startswith(("lib://", "$(vRuta")):
        return original
    if ctx is not None:
        carpeta = original[: len(original) - len(archivo)].rstrip("/\\")
        ctx.programa.decisiones.append(
            f"la carpeta {carpeta} de un archivo SAS pasa a vRuta_ARCHIVOS")
    return f"$(vRuta_ARCHIVOS)/{archivo}"


def _variable_ruta(ctx: Contexto, dataset: str) -> str:
    libref = dataset.split(".", 1)[0] if "." in dataset else "WORK"
    nombre = f"vRuta_{libref.upper()}"
    ctx.programa.rutas.setdefault(
        nombre, f"carpeta con los QVD de la biblioteca SAS {libref.upper()}: cada tabla SAS "
        "exportada como <tabla>.qvd (lib://espacio:conexion/carpeta)"
    )
    return f"$({nombre})"


def _conexion(ctx: Contexto, motor: str, alias: str | None) -> str:
    nombre = f"vConexion_{(alias or motor).upper()}"
    ctx.programa.conexiones.setdefault(nombre, f"conexión {motor} de {alias or motor}")
    return f"LIB CONNECT TO '$({nombre})';"


def _usos_de_fuente(ctx: Contexto, tabla: str, dataset: str) -> None:
    """Una fuente se carga una vez y se libera tras su último consumidor de todas las lecturas."""
    if dataset:
        ctx.usos_restantes[tabla] = max(ctx.usos_restantes.get(tabla, 1),
                                        ctx.usos_fuente.get(dataset.casefold(), 1))


def leer(op: Operator, ctx: Contexto) -> list[Sentencia]:
    ev = ctx.evidencia(op)
    productor = [src for src, _ in ctx.preds[op.id] if src in ctx.tabla_de]
    if productor:  # relee un dataset que el programa ya produjo: misma tabla
        ctx.enlazar(op, ctx.tabla_de[productor[0]])
        return []
    fallido = [src for src, _ in ctx.preds[op.id] if src in ctx.fallidos]
    if fallido:  # su productor quedó pendiente: la tabla no existe, no se lee de la biblioteca
        ctx.tabla_de[op.id] = ctx.tabla_pendiente(fallido[0])
        return []
    if op.status == "hueco":
        return [ctx.pendiente(op, str(op.params.get("pending_code") or "Q-LECTURA-SIN-REGLA"),
                              "; ".join(op.notes) or "lectura sin resolver")]
    dataset = str(op.params.get("dataset") or "")
    if dataset and dataset.casefold() in ctx.fuentes:  # ya cargada: otra carga se concatenaría
        tabla = ctx.fuentes[dataset.casefold()]
        ctx.tabla_de[op.id] = tabla
        return []
    tabla = ctx.grafias(tabla_de_dataset(dataset)) if dataset else ctx.temporal()
    if dataset:
        ctx.fuentes[dataset.casefold()] = tabla
    sql = op.params.get("sql")
    if sql:
        motor = str(op.params.get("engine") or "impala")
        texto = f"[{tabla}]:\nNoConcatenate\nLOAD *;\nSQL {plantilla_texto(str(sql))};"
        ctx.registrar(op, tabla, None)
        _usos_de_fuente(ctx, tabla, dataset)
        return [Sentencia(_conexion(ctx, motor, op.params.get("connection_alias")), ev),
                Sentencia(texto, ev)]
    ruta = f"{_variable_ruta(ctx, dataset)}/{tabla_de_dataset(dataset).split('.')[-1]}.qvd"
    ctx.registrar(op, tabla, None)
    _usos_de_fuente(ctx, tabla, dataset)
    supuesto = "las lecturas de bibliotecas SAS suponen sus tablas exportadas a QVD en vRuta_<LIB>"
    if supuesto not in ctx.programa.decisiones:
        ctx.programa.decisiones.append(supuesto)
    return [Sentencia(f"[{tabla}]:\nNoConcatenate\nLOAD *\nFROM [{ruta}] (qvd);", ev)]


def _opciones_formato(op: Operator) -> tuple[str, str | None, str | None]:
    """Formato Qlik de un `read_file`: (opciones entre paréntesis, código, motivo)."""
    dbms = str(op.params.get("dbms") or "").lower()
    # `DBMS=` es opcional para un `.csv` (proc, p. 1333).
    if not dbms and re.search(r"(?i)\.csv['\"]?\s*$", str(op.params.get("datafile") or "")):
        dbms = "csv"
    if dbms in _EXCEL:
        hoja = op.params.get("sheet")
        tabla = f", table is {literal(str(hoja))}" if hoja else ""
        return f"(ooxml, embedded labels{tabla})", None, None
    if dbms in _CSV or op.params.get("file_format") == "delimited":
        delim = op.params.get("delimiter") or ("," if dbms == "csv" else "\\t")
        etiquetas = "embedded labels" if op.params.get("getnames", True) else "no labels"
        desde = op.params.get("firstobs")
        saltar = f", header is {int(desde) - 1} lines" if desde and int(desde) > 2 else ""
        formato = f"(txt, utf8, {etiquetas}, delimiter is {literal(str(delim))}, msq{saltar})"
        return formato, None, None
    return "", "Q-FORMATO-ENTRADA", f"formato de entrada {dbms or '?'} sin equivalente"


def leer_archivo(op: Operator, ctx: Contexto) -> list[Sentencia]:
    if op.params.get("file_format") == "datalines":
        from sgm.qlik.script.datos_datalines import leer_datalines

        return leer_datalines(op, ctx)
    ev = ctx.evidencia(op)
    opciones, codigo, motivo = _opciones_formato(op)
    if codigo:
        return [ctx.pendiente(op, codigo, motivo or "")]
    salidas = op.params.get("outputs") or []
    tabla = ctx.grafias(tabla_de_dataset(str(salidas[0]))) if salidas else ctx.temporal()
    ruta = _ruta(op.params.get("datafile"), ctx)
    ctx.programa.rutas.setdefault("vRuta_ARCHIVOS", "carpeta de los archivos de entrada")
    nombres = [str(n) for n in op.params.get("input_names", [])]
    campos = ", ".join(f"[{ctx.grafias(n)}]" for n in nombres) if nombres else "*"
    ctx.registrar(op, tabla, [ctx.grafias(n) for n in nombres] or None)
    texto = f"[{tabla}]:\nNoConcatenate\nLOAD {campos}\nFROM [{ruta}] {opciones};"
    estado = "parcial" if nombres and op.params.get("file_format") else "soportado"
    return [Sentencia(texto, ev, estado)]


def leer_en_linea(op: Operator, ctx: Contexto) -> list[Sentencia]:
    ev = ctx.evidencia(op)
    filas = op.params.get("rows") or []
    columnas = [ctx.grafias(str(c)) for c in op.params.get("columns", [])]
    if not columnas:
        return [ctx.pendiente(op, "Q-INSERT-SIN-COLUMNAS", "INSERT … VALUES sin lista de columnas")]
    salidas = op.params.get("outputs") or []
    tabla = ctx.grafias(tabla_de_dataset(str(salidas[0]))) if salidas else ctx.temporal()
    ctx.registrar(op, tabla, columnas)
    if not filas:  # tabla vacía de un CREATE TABLE con columnas
        nulos = ", ".join(f"Null() AS [{c}]" for c in columnas)
        return [Sentencia(f"[{tabla}]:\nNoConcatenate\nLOAD {nulos}\nAUTOGENERATE 0;", ev)]
    cuerpo = "\n".join(", ".join(str(v) for v in fila) for fila in filas)
    texto = f"[{tabla}]:\nNoConcatenate\nLOAD * INLINE [\n{', '.join(columnas)}\n{cuerpo}\n];"
    return [Sentencia(texto, ev, "parcial", "Q-INLINE-COMILLAS",
                      "los valores de texto de INLINE llevan las comillas del SQL original")]


def escribir(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entradas = ctx.entradas(op)
    dataset = str(op.params.get("dataset") or "")
    if not entradas:
        if any(ctx.plan.graph.operator(src).kind == "exec_sql"
               for src, _ in ctx.preds[op.id] if src in ctx.plan.graph):
            return [Sentencia(f"// {dataset} queda en el motor: la crea el SQL del motor",
                              ctx.evidencia(op), "reemplazado")]
        return [ctx.pendiente(op, "Q-ESCRITURA-SIN-ORIGEN", f"{dataset} no tiene tabla de origen")]
    tabla = entradas[0]
    nombre = tabla_de_dataset(dataset).split(".")[-1]
    ruta = f"{_variable_ruta(ctx, dataset)}/{nombre}.qvd"
    ctx.finales.add(tabla)
    return [
        Sentencia(f"STORE [{tabla}] INTO [{ruta}] (qvd);", ctx.evidencia(op)),
        Sentencia(f"TRACE {nombre} guardada: $(=NoOfRows('{tabla}')) filas;"),
    ]


def _datasets_escritos(ctx: Contexto) -> set[str]:
    """Nombres (sin grafía) de las tablas que algún operador del plan crea."""
    nombres: set[str] = set()
    for otro in ctx.plan.graph.operators():
        for clave in ("target", "targets", "outputs", "dataset"):
            valor = otro.params.get(clave)
            for nombre in [valor] if isinstance(valor, str) else (valor or []):
                if isinstance(nombre, str):
                    nombres.add(tabla_de_dataset(nombre).casefold())
    return nombres


def declaradas_vacias(op: Operator, ctx: Contexto) -> list[Sentencia]:
    """Salidas que el DATA step declara y ningún operador escribe (un OUTPUT explícito no llena
    las demás): SAS las crea con cero filas. Se cargan vacías con la estructura de la entrada y
    se guardan como un `write`."""
    escritos = _datasets_escritos(ctx)
    faltan = [
        str(d) for d in op.params.get("declared_outputs") or []
        if tabla_de_dataset(str(d)).casefold() not in escritos
        and tabla_de_dataset(str(d)).casefold() not in ctx.vacias
    ]
    entradas = ctx.entradas(op)
    if not faltan or not entradas:
        return []
    origen = entradas[0]
    if origen in ctx.usos_restantes:
        ctx.usos_restantes[origen] += len(faltan)  # cada tabla vacía es un consumidor más
    salida: list[Sentencia] = []
    for dataset in faltan:
        ctx.vacias.add(tabla_de_dataset(dataset).casefold())
        tabla = ctx.grafias(tabla_de_dataset(dataset))
        nombre = tabla_de_dataset(dataset).split(".")[-1]
        ruta = f"{_variable_ruta(ctx, dataset)}/{nombre}.qvd"
        ctx.finales.add(tabla)
        salida += [
            Sentencia(cargar_residente(tabla, origen, "*", donde="1 = 0"), ctx.evidencia(op)),
            Sentencia(f"STORE [{tabla}] INTO [{ruta}] (qvd);"),
            Sentencia(f"TRACE {nombre} guardada: $(=NoOfRows('{tabla}')) filas;"),
            *ctx.consumir(origen),
        ]
    return salida


def escribir_archivo(op: Operator, ctx: Contexto) -> list[Sentencia]:
    entradas = ctx.entradas(op)
    if not entradas:
        return [ctx.pendiente(op, "Q-ESCRITURA-SIN-ORIGEN", "no hay tabla de origen")]
    tabla = entradas[0]
    dbms = str(op.params.get("dbms") or "").lower()
    ruta = _ruta(op.params.get("outfile"), ctx)
    ctx.programa.rutas.setdefault("vRuta_ARCHIVOS", "carpeta de los archivos de salida")
    ctx.finales.add(tabla)
    ev = ctx.evidencia(op)
    if dbms in _EXCEL:
        csv = re.sub(r"(?i)\.xlsx?$", "", ruta) + ".csv"
        return [Sentencia(f"STORE [{tabla}] INTO [{csv}] (txt, delimiter is ';');", ev, "parcial",
                          "Q-EXCEL-COMO-CSV", "STORE no escribe xlsx; se guarda como CSV "
                          "(store.md)")]
    if dbms in _CSV or not dbms:
        delim = op.params.get("delimiter") or ","
        destino = f"STORE [{tabla}] INTO [{ruta}] (txt, delimiter is {literal(str(delim))});"
        return [Sentencia(destino, ev)]
    return [ctx.pendiente(op, "Q-FORMATO-SALIDA", f"formato de salida {dbms} sin equivalente")]


def descartar(op: Operator, ctx: Contexto) -> list[Sentencia]:
    sentencias = []
    for tabla in op.params.get("tables", []):
        nombre = ctx.grafias(tabla_de_dataset(str(tabla)))
        sentencias.append(Sentencia(f"DROP TABLE [{nombre}];", ctx.evidencia(op), "reemplazado"))
    return sentencias


def ejecutar_sql(op: Operator, ctx: Contexto) -> list[Sentencia]:
    ev = ctx.evidencia(op)
    motor = str(op.params.get("engine") or "impala")
    sql = plantilla_texto(str(op.params.get("sql") or ""))
    config = (f"activar «Allow non-SELECT queries» en la conexión de {motor}: "
              "SQL … !EXECUTE_NON_SELECT_QUERY lo exige")
    return [
        Sentencia(_conexion(ctx, motor, op.params.get("connection_alias")), ev),
        Sentencia(f"SQL {sql} !EXECUTE_NON_SELECT_QUERY;", ev, config=config),
    ]
