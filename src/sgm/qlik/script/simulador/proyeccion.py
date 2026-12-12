"""Lista de campos de un LOAD: proyección, agrupación, DISTINCT y ORDER BY.

Referencias: `load-statement.md` (lista de campos con AS, GROUP BY, DISTINCT y ORDER BY),
`sum.md` y las funciones de agregación de `funciones.py`.

Supuestos no confirmados en las páginas consultadas, documentados aquí para que se vean:
- ORDER BY pone NULL primero, después los números (orden numérico) y al final el texto.
- Un LOAD con agregación y sin GROUP BY agrupa todas las filas en un único grupo.
"""

from __future__ import annotations

import re
from decimal import Decimal

from .agregados import agregar
from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import evaluar
from .expresion import parsear
from .funciones import AGREGADOS
from .lexico import dividir_top
from .tablas import Tabla, formatear, numero

_NOMBRE = re.compile(r"^\[([^\]]+)\]$|^(\w+)$")
_SENTIDO = re.compile(r"(?i)\s+(asc|desc)$")
_ITEM_AS = re.compile(r"(?is)^(.+)\s+AS\s+(\[[^\]]+\]|\w+)$")


def items_de(campos: str, origen: Tabla) -> list[tuple[str, tuple]]:
    """Pares (nombre de salida, nodo) de la lista de campos; `*` expande a todas las columnas."""
    items: list[tuple[str, tuple]] = []
    for pieza in dividir_top(campos):
        texto = pieza.strip()
        if not texto:
            raise SimuladorNoSoporta("LOAD con un campo vacío")
        if texto == "*":
            items.extend((columna, ("campo", columna)) for columna in origen.columnas)
            continue
        coincidencia = _ITEM_AS.match(texto)
        expresion, alias = (
            (coincidencia.group(1).strip(), _nombre(coincidencia.group(2)))
            if coincidencia is not None
            else (texto, None)
        )
        nodo = parsear(expresion)
        if alias is None:
            if nodo[0] != "campo":
                raise SimuladorNoSoporta(f"expresión sin AS: {expresion[:40]!r}")
            alias = nodo[1]
        items.append((alias, nodo))
    return items


def _nombre(texto: str) -> str:
    coincidencia = _NOMBRE.match(texto.strip())
    if coincidencia is None:
        raise SimuladorNoSoporta(f"nombre de campo no válido: {texto!r}")
    return coincidencia.group(1) or coincidencia.group(2)


def es_agregado(nodo: tuple) -> bool:
    return nodo[0] == "llamada" and nodo[1] in AGREGADOS


def claves_grupo(texto: str) -> list[str]:
    claves: list[str] = []
    for pieza in dividir_top(texto):
        if not pieza.strip():
            continue
        nodo = parsear(pieza.strip())
        if nodo[0] != "campo":
            raise SimuladorNoSoporta("GROUP BY solo acepta nombres de campo")
        claves.append(nodo[1])
    return claves


def proyectar(items: list[tuple[str, tuple]], filas: list, ambito: dict, estado: Estado) -> list:
    return [
        tuple(formatear(evaluar(nodo, ambito, fila, estado)) for _, nodo in items)
        for fila in filas
    ]


def filas_agrupadas(
    items: list[tuple[str, tuple]],
    claves: list[str],
    filas: list[tuple],
    ambito: dict[str, int],
    estado: Estado,
) -> list[tuple]:
    """Una fila por grupo; las agregaciones se calculan sobre las filas del grupo."""
    grupos: dict[tuple, list[tuple]] = {}
    for fila in filas:
        clave = tuple(formatear(evaluar(("campo", c), ambito, fila, estado)) for c in claves)
        grupos.setdefault(clave, []).append(fila)
    nombres_clave = {c.lower() for c in claves}
    resultado: list[tuple] = []
    for grupo in grupos.values():
        registro: list[str | None] = []
        for _, nodo in items:
            if es_agregado(nodo):
                valor = agregar(nodo[1], nodo[2], grupo, ambito, estado)
            elif nodo[0] == "campo" and nodo[1].lower() in nombres_clave:
                valor = evaluar(nodo, ambito, grupo[0], estado)
            else:
                raise SimuladorNoSoporta(
                    "con GROUP BY solo se admiten campos agrupados y agregaciones"
                )
            registro.append(formatear(valor))
        resultado.append(tuple(registro))
    return resultado


def distinguir(filas: list[tuple]) -> list[tuple]:
    """Conserva la primera aparición de cada fila (`load-statement.md`, DISTINCT)."""
    vistos: set[tuple] = set()
    salida: list[tuple] = []
    for fila in filas:
        if fila not in vistos:
            vistos.add(fila)
            salida.append(fila)
    return salida


def ordenar(filas: list[tuple], columnas: tuple[str, ...], orden: str) -> list[tuple]:
    """ORDER BY por nombre o número de campo, con `asc`/`desc` (`load-statement.md`, ejemplos)."""
    criterios: list[tuple[int, bool]] = []
    nombres = [columna.lower() for columna in columnas]
    for pieza in dividir_top(orden):
        texto = pieza.strip()
        descendente = False
        sentido = _SENTIDO.search(texto)
        if sentido is not None:
            descendente = sentido.group(1).lower() == "desc"
            texto = texto[: sentido.start()].strip()
        if texto.isdigit() and 1 <= int(texto) <= len(nombres):
            criterios.append((int(texto) - 1, descendente))
            continue
        coincidencia = _NOMBRE.match(texto)
        if coincidencia is None:
            raise SimuladorNoSoporta(f"ORDER BY con expresión no soportada: {pieza!r}")
        nombre = coincidencia.group(1) or coincidencia.group(2)
        if nombre.lower() not in nombres:
            raise SimuladorNoSoporta(f"ORDER BY por campo ausente: {nombre!r}")
        criterios.append((nombres.index(nombre.lower()), descendente))
    resultado = list(filas)
    for indice, descendente in reversed(criterios):  # orden estable: último criterio primero
        resultado.sort(key=lambda fila, i=indice: _clave_orden(fila[i]), reverse=descendente)
    return resultado


def _clave_orden(valor: str | None) -> tuple:
    if valor is None:
        return (0, Decimal(0), "")
    numeral = numero(valor)
    if numeral is not None:
        return (1, numeral, "")
    return (2, Decimal(0), valor)
