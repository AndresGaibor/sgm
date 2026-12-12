"""Sentencias LOAD del simulador: prefijos de tabla, origen, WHERE y registro de la tabla.

Referencias: `load-statement.md` (cláusulas FROM, RESIDENT y WHERE), `resident.md` (carga desde
una tabla ya cargada), `concatenate.md` y `concatenate-tables.md` (concatenación por nombre de
campo y `NoConcatenate`), `join.md` (sin tipo, JOIN es OUTER).

Los campos, la agrupación, DISTINCT y ORDER BY están en `proyeccion.py`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .combinar import concatenar, concatenar_auto, unir
from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import evaluar
from .expresion import parsear
from .lexico import dividir_top, enmascarar
from .proyeccion import (
    claves_grupo,
    distinguir,
    es_agregado,
    filas_agrupadas,
    items_de,
    ordenar,
    proyectar,
)
from .tablas import Tabla, leer_csv, verdad

_PREFIJO = re.compile(
    r"(?is)^(?:\[(?P<etiqueta>[^\]]+)\]\s*:\s*)?"
    r"(?:(?P<noconc>NOCONCATENATE)\s+"
    r"|CONCATENATE\s*\(\s*\[(?P<conc>[^\]]+)\]\s*\)\s*"
    r"|(?P<join>(?:LEFT\s+|RIGHT\s+|INNER\s+|OUTER\s+)?JOIN)\s*\(\s*\[(?P<jt>[^\]]+)\]\s*\)\s*)?"
    r"LOAD\b(?P<cuerpo>.*)$"
)
_SECCIONES = re.compile(
    r"\b(FROM|RESIDENT|INLINE|AUTOGENERATE|WHERE|GROUP\s+BY|ORDER\s+BY)\b", re.IGNORECASE
)
_DISTINCT = re.compile(r"(?i)^DISTINCT\b")
_TABLA = re.compile(r"^\[([^\]]+)\]$")
_ARCHIVO = re.compile(r"(?s)^\[([^\]]+)\]\s*\((.*)\)$")
_DELIMITADOR = re.compile(r"(?i)^delimiter\s+is\s+'(.)'$")


@dataclass(frozen=True)
class Opciones:
    """Opciones de archivo de `FROM [ruta] (…)` o `STORE … (…)`."""

    formato: str | None
    delimitador: str | None
    etiquetas: bool


def es_load(texto: str) -> bool:
    """Indica si la sentencia (sin `;`) es un LOAD, con o sin prefijo de tabla."""
    return _PREFIJO.match(texto) is not None


def leer_opciones(texto: str) -> Opciones:
    """Interpreta `txt`, `qvd`, `embedded labels`, `delimiter is 'c'`, `utf8` y `msq`.

    Cualquier otra opción lanza `SimuladorNoSoporta`; no se ignora (`load-statement.md`).
    """
    formato: str | None = None
    delimitador: str | None = None
    etiquetas = False
    for opcion in (parte.strip() for parte in dividir_top(texto)):
        minuscula = opcion.lower()
        if minuscula in ("txt", "qvd"):
            if formato is not None:
                raise SimuladorNoSoporta("formato de archivo repetido en las opciones")
            formato = minuscula
        elif minuscula in ("utf8", "msq"):
            continue
        elif minuscula == "embedded labels":
            etiquetas = True
        else:
            coincidencia = _DELIMITADOR.match(opcion)
            if coincidencia is None:
                raise SimuladorNoSoporta(f"opción de archivo no soportada: {opcion!r}")
            delimitador = coincidencia.group(1)
    return Opciones(formato, delimitador, etiquetas)


def ejecutar_load(texto: str, estado: Estado) -> None:
    """Ejecuta un LOAD ya expandido (sin `;`) y registra la tabla resultante."""
    prefijo = _PREFIJO.match(texto)
    if prefijo is None:
        raise SimuladorNoSoporta("sentencia LOAD no reconocida")
    campos, secciones = _secciones(prefijo.group("cuerpo"))
    distinct = _DISTINCT.match(campos.strip()) is not None
    if distinct:
        campos = _DISTINCT.sub("", campos.strip(), count=1)
    origen = _origen(secciones, estado)
    ambito = {columna.lower(): i for i, columna in enumerate(origen.columnas)}
    filas = origen.filas
    if "WHERE" in secciones:
        filas = _filtrar(secciones["WHERE"], filas, ambito, estado)
    items = items_de(campos, origen)
    agrupando = "GROUP BY" in secciones or any(es_agregado(nodo) for _, nodo in items)
    if agrupando:
        claves = claves_grupo(secciones.get("GROUP BY", ""))
        filas = filas_agrupadas(items, claves, filas, ambito, estado)
    else:
        filas = proyectar(items, filas, ambito, estado)
    columnas = tuple(alias for alias, _ in items)
    if len({columna.lower() for columna in columnas}) != len(columnas):
        raise SimuladorNoSoporta("LOAD con nombres de campo repetidos")
    if distinct:
        filas = distinguir(filas)
    if "ORDER BY" in secciones:
        filas = ordenar(filas, columnas, secciones["ORDER BY"])
    _registrar(prefijo, Tabla(columnas, filas), estado)


def _secciones(cuerpo: str) -> tuple[str, dict[str, str]]:
    """Separa los campos de las cláusulas, buscando las palabras clave a profundidad 0."""
    marcas = list(_SECCIONES.finditer(enmascarar(cuerpo)))
    campos = cuerpo[: marcas[0].start()] if marcas else cuerpo
    secciones: dict[str, str] = {}
    for indice, marca in enumerate(marcas):
        fin = marcas[indice + 1].start() if indice + 1 < len(marcas) else len(cuerpo)
        clave = " ".join(marca.group(1).upper().split())
        if clave in secciones:
            raise SimuladorNoSoporta(f"cláusula {clave} repetida en el LOAD")
        secciones[clave] = cuerpo[marca.end() : fin].strip()
    if not campos.strip():
        raise SimuladorNoSoporta("LOAD sin campos")
    return campos, secciones


def _origen(secciones: dict[str, str], estado: Estado) -> Tabla:
    """Tabla de la que se carga: `RESIDENT [t]` o `FROM [ruta] (opciones)`."""
    if "INLINE" in secciones or "AUTOGENERATE" in secciones:
        raise SimuladorNoSoporta("LOAD INLINE o AUTOGENERATE no soportado por el simulador")
    residente = secciones.get("RESIDENT")
    desde = secciones.get("FROM")
    if (residente is None) == (desde is None):
        raise SimuladorNoSoporta("LOAD sin origen único (RESIDENT o FROM)")
    if residente is not None:
        coincidencia = _TABLA.match(residente)
        if coincidencia is None:
            raise SimuladorNoSoporta(f"RESIDENT sin nombre de tabla: {residente[:40]!r}")
        return estado.tabla(coincidencia.group(1))
    archivo = _ARCHIVO.match(desde or "")
    if archivo is None:
        raise SimuladorNoSoporta(f"FROM sin ruta entre corchetes: {(desde or '')[:40]!r}")
    return _leer_archivo(archivo.group(1), leer_opciones(archivo.group(2)), estado)


def _leer_archivo(ruta: str, opciones: Opciones, estado: Estado) -> Tabla:
    """CSV de `entradas/` por nombre base, o QVD guardado antes en esta ejecución."""
    nombre = re.split(r"[/\\]", ruta)[-1]
    if opciones.formato == "qvd":
        if nombre.lower() not in estado.qvd:
            raise SimuladorNoSoporta(f"QVD no guardado en esta ejecución: {nombre}")
        return estado.qvd[nombre.lower()]
    if opciones.formato != "txt":
        raise SimuladorNoSoporta(f"formato de LOAD no soportado para {nombre}")
    if not opciones.etiquetas or opciones.delimitador is None:
        raise SimuladorNoSoporta(f"{nombre}: txt exige 'embedded labels' y 'delimiter is'")
    return leer_csv(_archivo_entrada(estado, nombre), opciones.delimitador)


def _archivo_entrada(estado: Estado, nombre: str) -> Path:
    ruta = estado.entradas / nombre
    if ruta.is_file():
        return ruta
    if estado.entradas.is_dir():
        for candidato in estado.entradas.iterdir():
            if candidato.name.lower() == nombre.lower():
                return candidato
    raise SimuladorNoSoporta(f"archivo de entrada no encontrado: {nombre}")


def _filtrar(where: str, filas: list[tuple], ambito: dict[str, int], estado: Estado) -> list:
    """Filas en las que la condición es verdadera; NULL no cuenta (`null-value-handling.md`)."""
    nodo = parsear(where)
    return [fila for fila in filas if verdad(evaluar(nodo, ambito, fila, estado)) is True]


def _registrar(prefijo: re.Match[str], nueva: Tabla, estado: Estado) -> None:
    """Guarda la tabla según el prefijo: JOIN, Concatenate, NoConcatenate o auto-concatenación."""
    if prefijo.group("join") is not None:
        destino = prefijo.group("jt")
        partes = prefijo.group("join").upper().split()
        tipo_join = partes[0] if len(partes) == 2 else "OUTER"
        estado.guardar(destino, unir(estado.tabla(destino), nueva, tipo_join))
        return
    if prefijo.group("conc") is not None:
        destino = prefijo.group("conc")
        estado.guardar(destino, concatenar(estado.tabla(destino), nueva))
        return
    etiqueta = prefijo.group("etiqueta")
    if etiqueta is None:
        raise SimuladorNoSoporta("LOAD sin etiqueta de tabla")
    existente = estado.tablas.get(etiqueta.lower())
    if prefijo.group("noconc") is not None:
        if existente is not None:
            raise SimuladorNoSoporta(f"NoConcatenate sobre la tabla existente {etiqueta!r}")
        estado.guardar(etiqueta, nueva)
    elif existente is None:
        estado.guardar(etiqueta, nueva)
    else:
        estado.guardar(etiqueta, concatenar_auto(existente[1], nueva))
