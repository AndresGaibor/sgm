"""Despacho de las sentencias simples del simulador: SET, LET, STORE, DROP, TRACE, includes y LOAD.

Referencias: `set.md` y `let.md` (SET guarda texto literal; LET evalúa la expresión), `store.md`
(STORE con `txt` y `qvd`), `drop.md`, `trace.md` (solo escribe en el registro, no cambia datos),
`include.md` y `dollar-sign-expansion.md` (`$(Must_Include=…)`), `exit.md`.

Convenciones del harness, no tomadas de Qlik:
- Las rutas `vRuta_*` no se leen de `entorno.qvs`: `simular` las define vacías y el simulador
  resuelve cada archivo por su nombre base dentro de `entradas/` o `salidas/`.
- Un `STORE` a `txt` escribe el CSV en `salidas/` con el nombre base; a `qvd`, guarda la tabla en
  memoria para que un LOAD posterior la lea.
- Las exportaciones se devuelven con el nombre base en minúsculas, sin extensión.
"""

from __future__ import annotations

import re
from pathlib import Path

from .cargar import ejecutar_load, es_load, leer_opciones
from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import evaluar
from .expresion import parsear
from .lexico import Sentencia
from .tablas import escribir_csv, formatear
from .variables import expandir

_MUST_INCLUDE = re.compile(r"(?is)^\$\(\s*Must_Include\s*=\s*(.+?)\s*\)$")
_ASIGNACION = re.compile(r"(?is)^(SET|LET)\s+(\w+)\s*=\s*(.*)$")
_STORE = re.compile(r"(?is)^STORE\s+\[([^\]]+)\]\s+INTO\s+\[([^\]]+)\]\s*\((.*)\)$")
_DROP = re.compile(r"(?is)^DROP\s+TABLE\s+\[([^\]]+)\]$")
_PALABRA = re.compile(r"[A-Za-z_]+")
_ENTORNO = "entorno.qvs"


def ejecutar_simple(sentencia: Sentencia, estado: Estado) -> None:
    """Ejecuta una sentencia que no abre bloque; lo que no se conoce lanza error con su línea."""
    try:
        _despachar(sentencia.texto.strip(), estado)
    except SimuladorNoSoporta as error:
        if error.linea is not None:
            raise
        raise SimuladorNoSoporta(error.motivo, sentencia.linea) from error


def _despachar(texto: str, estado: Estado) -> None:
    include = _MUST_INCLUDE.match(texto)
    if include is not None:
        _include(include.group(1), estado)
        return
    if es_load(texto):
        ejecutar_load(expandir(texto, estado), estado)
        return
    palabra = _PALABRA.match(texto)
    clave = palabra.group(0).upper() if palabra is not None else ""
    if clave == "TRACE":
        return
    if clave == "SET" or clave == "LET":
        _asignar(expandir(texto, estado), estado)
    elif clave == "STORE":
        _store(expandir(texto, estado), estado)
    elif clave == "DROP":
        _drop(expandir(texto, estado), estado)
    elif clave == "EXIT":
        raise SimuladorNoSoporta("EXIT SCRIPT no soportado: el simulador ejecuta todo el script")
    elif clave == "SQL":
        raise SimuladorNoSoporta("SQL no simulable: no hay motor de base de datos en el simulador")
    elif clave == "LIB":
        raise SimuladorNoSoporta("LIB CONNECT no simulable: no hay conexión en el simulador")
    else:
        raise SimuladorNoSoporta(f"sentencia no soportada: {texto[:40]!r}")


def _include(ruta: str, estado: Estado) -> None:
    """Solo `entorno.qvs` se admite: sus rutas ya las define el harness (ver el módulo)."""
    nombre = _nombre_base(ruta)
    if nombre.lower() != _ENTORNO:
        raise SimuladorNoSoporta(
            f"Must_Include de {nombre!r} no soportado: el simulador solo conoce {_ENTORNO}"
        )


def _asignar(texto: str, estado: Estado) -> None:
    """`SET nombre = texto;` guarda el texto; `LET nombre = expr;` guarda el valor evaluado."""
    coincidencia = _ASIGNACION.match(texto)
    if coincidencia is None:
        raise SimuladorNoSoporta(f"SET o LET no reconocido: {texto[:40]!r}")
    tipo = coincidencia.group(1).upper()
    nombre, valor = coincidencia.group(2), coincidencia.group(3)
    if tipo == "SET":
        if nombre.lower() == "errormode":
            if valor.strip() != "1":
                raise SimuladorNoSoporta("SET ErrorMode solo se simula con el valor 1")
            return
        estado.vars[nombre.lower()] = _literal(valor.strip())
        return
    resultado = evaluar(parsear(valor.strip()), None, None, estado)
    estado.vars[nombre.lower()] = formatear(resultado) or ""


def _literal(texto: str) -> str:
    """Quita las comillas simples de un literal SET (`''` dentro de la cadena es una comilla)."""
    if len(texto) >= 2 and texto[0] == "'" and texto[-1] == "'":
        return texto[1:-1].replace("''", "'")
    return texto


def _store(texto: str, estado: Estado) -> None:
    coincidencia = _STORE.match(texto)
    if coincidencia is None:
        raise SimuladorNoSoporta(f"STORE no reconocido: {texto[:40]!r}")
    tabla = estado.tabla(coincidencia.group(1))
    nombre = _nombre_base(coincidencia.group(2))
    base = nombre.rsplit(".", 1)[0]
    opciones = leer_opciones(coincidencia.group(3))
    if opciones.formato == "txt":
        if opciones.delimitador is None:
            raise SimuladorNoSoporta(f"STORE a {nombre}: txt exige 'delimiter is'")
        estado.salidas.mkdir(parents=True, exist_ok=True)
        escribir_csv(Path(estado.salidas) / nombre, tabla, opciones.delimitador)
    elif opciones.formato == "qvd":
        estado.qvd[nombre.lower()] = tabla
    else:
        raise SimuladorNoSoporta(f"STORE a {nombre}: formato no soportado (txt o qvd)")
    estado.exportadas[base.lower()] = tabla


def _drop(texto: str, estado: Estado) -> None:
    coincidencia = _DROP.match(texto)
    if coincidencia is None:
        raise SimuladorNoSoporta(f"DROP no soportado: {texto[:40]!r}")
    nombre = coincidencia.group(1)
    estado.tabla(nombre)
    del estado.tablas[nombre.lower()]


def _nombre_base(ruta: str) -> str:
    return re.split(r"[/\\]", ruta)[-1]
