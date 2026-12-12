"""Grafo estático de impacto: qué módulos dependen de qué, y qué archivos de datos cita cada uno.

Son funciones puras (sin git ni disco): reciben textos y nombres y devuelven conjuntos.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

MAX_LITERAL = 200


@dataclass(frozen=True)
class Analisis:
    """Lo que un módulo declara: nombres que importa y cadenas que contiene."""

    importa: tuple[str, ...]
    literales: tuple[str, ...]


def nombre_modulo(ruta: str) -> str:
    """`src/sgm/ir/x.py` -> `sgm.ir.x`; `__init__.py` da el paquete."""
    ruta = ruta.removeprefix("src/")
    ruta = ruta.removesuffix(".py")
    partes = ruta.split("/")
    if partes[-1] == "__init__":
        partes = partes[:-1]
    return ".".join(partes)


def _paquete(ruta: str) -> list[str]:
    nombre = nombre_modulo(ruta).split(".")
    return nombre if ruta.endswith("__init__.py") else nombre[:-1]


def analizar(ruta: str, texto: str) -> Analisis:
    """Imports absolutos y relativos resueltos, más las constantes de texto cortas de una línea."""
    try:
        arbol = ast.parse(texto)
    except (SyntaxError, ValueError):
        return Analisis((), ())
    importa: set[str] = set()
    literales: set[str] = set()
    paquete = _paquete(ruta)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            importa.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level:
                base = paquete[: len(paquete) - (nodo.level - 1)] if nodo.level > 1 else paquete
                modulo = ".".join([*base, *([nodo.module] if nodo.module else [])])
            else:
                modulo = nodo.module or ""
            if modulo:
                importa.add(modulo)
                importa.update(f"{modulo}.{alias.name}" for alias in nodo.names)
        elif isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
            valor = nodo.value.replace("\\", "/")
            if valor and len(valor) <= MAX_LITERAL and "\n" not in valor:
                literales.add(valor)
    return Analisis(tuple(sorted(importa)), tuple(sorted(literales)))


def resolver(nombre: str, modulos: set[str]) -> set[str]:
    """Módulo del repo al que apunta un nombre importado; vacío si es una biblioteca externa."""
    partes = nombre.split(".")
    prefijos = [".".join(partes[:n]) for n in range(len(partes), 0, -1)]
    for prefijo in prefijos:
        if prefijo in modulos:
            return {prefijo}
    for prefijo in prefijos:
        sufijo = "." + prefijo
        encontrados = {m for m in modulos if m.endswith(sufijo)}
        if encontrados:
            return encontrados
    return set()


def dependencias(
    analisis: Mapping[str, Analisis], rutas: Mapping[str, str]
) -> dict[str, set[str]]:
    """Para cada módulo, los módulos del repo de los que depende directamente."""
    modulos = set(rutas)
    por_ruta = {ruta: nombre for nombre, ruta in rutas.items()}
    deps: dict[str, set[str]] = {}
    for nombre, datos in analisis.items():
        alcanzados: set[str] = set()
        for importado in datos.importa:
            alcanzados |= resolver(importado, modulos)
        for literal in datos.literales:
            if literal in modulos:
                alcanzados.add(literal)
            elif literal in por_ruta:
                alcanzados.add(por_ruta[literal])
        ruta = rutas[nombre]
        if ruta.startswith("tests/"):
            carpeta = ruta.rsplit("/", 1)[0]
            while True:
                conftest = por_ruta.get(f"{carpeta}/conftest.py")
                if conftest:
                    alcanzados.add(conftest)
                if carpeta == "tests" or "/" not in carpeta:
                    break
                carpeta = carpeta.rsplit("/", 1)[0]
        if "." in nombre:
            padre = nombre.rsplit(".", 1)[0]
            if padre in modulos:
                alcanzados.add(padre)
        alcanzados.discard(nombre)
        deps[nombre] = alcanzados
    return deps


def cierre(raices: Iterable[str], deps: Mapping[str, set[str]]) -> set[str]:
    """Clausura transitiva de dependencias, con las raíces incluidas."""
    vistos: set[str] = set()
    pila = list(raices)
    while pila:
        actual = pila.pop()
        if actual in vistos:
            continue
        vistos.add(actual)
        pila.extend(deps.get(actual, ()))
    return vistos


def claves_de_archivo(ruta: str) -> set[str]:
    """Cadenas con las que un módulo puede citar un archivo de datos."""
    partes = ruta.split("/")
    claves = {ruta, partes[-1]}
    for n in range(1, len(partes)):
        carpeta = "/".join(partes[:n])
        if carpeta != "tests":
            claves.add(carpeta)
    if len(partes) > 2 and partes[0] == "tests":
        claves.add(partes[1])
    if "." in partes[-1]:
        extension = partes[-1].rsplit(".", 1)[1]
        claves.update({f".{extension}", f"*.{extension}", f"**/*.{extension}"})
    return claves


def citas(
    archivos: Iterable[str], literales: Mapping[str, Iterable[str]]
) -> dict[str, set[str]]:
    """Módulo -> archivos citados; `tests/` y `.py` solo los leen tests y tools."""
    indice: dict[str, set[str]] = {}
    for modulo, cadenas in literales.items():
        for cadena in cadenas:
            indice.setdefault(cadena, set()).add(modulo)
    resultado: dict[str, set[str]] = {}
    for archivo in archivos:
        restringido = archivo.startswith("tests/") or archivo.endswith(".py")
        lectores: set[str] = set()
        for clave in claves_de_archivo(archivo):
            lectores |= indice.get(clave, set())
        for modulo in lectores:
            if restringido and not modulo.startswith(("tests.", "tools.")):
                continue
            resultado.setdefault(modulo, set()).add(archivo)
    return resultado
