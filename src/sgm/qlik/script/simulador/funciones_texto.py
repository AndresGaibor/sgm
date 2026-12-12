"""Funciones de texto del simulador: Replace, PurgeChar, Repeat, Capitalize, Index, SubField, Match
y WildMatch.

Referencias: `string-functions.md` (Replace, PurgeChar, Repeat, Capitalize, Index, SubField),
`match.md` (devuelve la posición 1-based del primer argumento que coincide, o 0 si ninguno; la
comparación distingue mayúsculas) y `wildmatch.md` (`*` y `?` como comodines, sin distinguir
mayúsculas).

Supuestos no confirmados en las páginas consultadas: Index no solapa ocurrencias; SubField solo
acepta `field_no` positivo y lanza si el campo no existe; Repeat exige su segundo argumento;
Match y WildMatch con NULL en el valor buscado lanzan en lugar de devolver NULL.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from .ayudas import Funcion, aridad, entero, texto_obligatorio, texto_unario
from .errores import SimuladorNoSoporta
from .estado import Estado
from .tablas import formatear


def _replace(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("replace", args, 3, 3)
    texto = formatear(args[0])
    if texto is None:
        return None
    buscado = texto_obligatorio("replace", args[1])
    if buscado == "":
        raise SimuladorNoSoporta("replace() con cadena a buscar vacía: sin página verificada")
    return texto.replace(buscado, texto_obligatorio("replace", args[2]))


def _purgechar(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("purgechar", args, 2, 2)
    texto = formatear(args[0])
    if texto is None:
        return None
    quitar = set(texto_obligatorio("purgechar", args[1]))
    return "".join(caracter for caracter in texto if caracter not in quitar)


def _repeat(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("repeat", args, 2, 2)
    texto = formatear(args[0])
    if texto is None:
        return None
    veces = entero("repeat", args[1])
    if veces < 0:
        raise SimuladorNoSoporta("repeat() con número negativo de repeticiones")
    return texto * veces


def _capitalize(texto: str) -> str:
    return " ".join(palabra[:1].upper() + palabra[1:].lower() for palabra in texto.split(" "))


def _index(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("index", args, 2, 3)
    texto = formatear(args[0])
    if texto is None:
        return None
    buscado = texto_obligatorio("index", args[1])
    ocurrencia = entero("index", args[2]) if len(args) == 3 else 1
    if buscado == "" or ocurrencia == 0:
        raise SimuladorNoSoporta("index() con cadena vacía o número de ocurrencia cero")
    posiciones: list[int] = []
    hallazgo = texto.find(buscado)
    while hallazgo >= 0:
        posiciones.append(hallazgo + 1)
        hallazgo = texto.find(buscado, hallazgo + len(buscado))
    indice = ocurrencia - 1 if ocurrencia > 0 else ocurrencia
    if not -len(posiciones) <= indice < len(posiciones):
        return Decimal(0)
    return Decimal(posiciones[indice])


def _subfield(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("subfield", args, 2, 3)
    texto = formatear(args[0])
    if texto is None:
        return None
    separador = texto_obligatorio("subfield", args[1])
    campo = entero("subfield", args[2]) if len(args) == 3 else 1
    partes = texto.split(separador)
    if separador == "" or not 1 <= campo <= len(partes):
        raise SimuladorNoSoporta(f"subfield() sin campo {campo}: sin página verificada")
    return partes[campo - 1]


def _candidatos(nombre: str, args: tuple[Any, ...]) -> tuple[str, list[str | None]]:
    aridad(nombre, args, 2, 99)
    buscado = formatear(args[0])
    if buscado is None:
        raise SimuladorNoSoporta(f"{nombre}() con NULL en el valor buscado: sin página verificada")
    return buscado, [formatear(valor) for valor in args[1:]]


def _match(args: tuple[Any, ...], _estado: Estado) -> object:
    buscado, opciones = _candidatos("match", args)
    for posicion, opcion in enumerate(opciones, start=1):
        if opcion == buscado:
            return Decimal(posicion)
    return Decimal(0)


def _patron(comodines: str) -> re.Pattern[str]:
    partes = [
        ".*" if caracter == "*" else "." if caracter == "?" else re.escape(caracter)
        for caracter in comodines
    ]
    return re.compile("".join(partes), re.IGNORECASE | re.DOTALL)


def _wildmatch(args: tuple[Any, ...], _estado: Estado) -> object:
    valor, patrones = _candidatos("wildmatch", args)
    for posicion, patron in enumerate(patrones, start=1):
        if patron is not None and _patron(patron).fullmatch(valor):
            return Decimal(posicion)
    return Decimal(0)


FUNCIONES_TEXTO: dict[str, Funcion] = {
    "replace": _replace,
    "purgechar": _purgechar,
    "repeat": _repeat,
    "capitalize": texto_unario("capitalize", _capitalize),
    "index": _index,
    "subfield": _subfield,
    "match": _match,
    "wildmatch": _wildmatch,
}
