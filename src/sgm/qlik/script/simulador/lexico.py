"""Léxico del `.qvs`: comentarios, cadenas, corchetes y paréntesis, y corte en sentencias.

Las palabras clave y las comas solo cuentan a profundidad 0, así que se buscan sobre una copia
enmascarada del texto (`enmascarar`) del mismo largo que el original.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errores import SimuladorNoSoporta


@dataclass(frozen=True)
class Sentencia:
    """Sentencia cruda, sin el `;` final, y la línea donde empieza."""

    texto: str
    linea: int


_PENDIENTE = re.compile(r"^[ \t]*//[ \t]*Pendiente:.*$", re.MULTILINE)


def saltar(texto: str, i: int) -> int:
    """Índice tras el token que empieza en `i`: cadena '…', corchetes […], paréntesis o carácter.

    Las cadenas siguen la regla de escape de Qlik: `''` dentro de `'…'` es una comilla
    (`docs/referencia/qlik/dollar-sign-expansion.md` y `load-statement.md`).
    """
    caracter = texto[i]
    if caracter == "'":
        j = i + 1
        while True:
            cierre = texto.find("'", j)
            if cierre < 0:
                raise SimuladorNoSoporta("cadena sin cerrar")
            if texto.startswith("''", cierre):
                j = cierre + 2
                continue
            return cierre + 1
    if caracter == "[":
        cierre = texto.find("]", i + 1)
        if cierre < 0:
            raise SimuladorNoSoporta("corchete sin cerrar")
        return cierre + 1
    if caracter == "(":
        j = i + 1
        while j < len(texto) and texto[j] != ")":
            j = saltar(texto, j)
        if j >= len(texto):
            raise SimuladorNoSoporta("paréntesis sin cerrar")
        return j + 1
    return i + 1


def enmascarar(texto: str) -> str:
    """Copia del mismo largo con el interior de cadenas, corchetes y paréntesis en blanco."""
    salida: list[str] = []
    i = 0
    while i < len(texto):
        if texto[i] in "'[(":
            fin = saltar(texto, i)
            salida.append(texto[i])
            salida.append(" " * (fin - i - 2))
            salida.append(texto[fin - 1])
            i = fin
        else:
            salida.append(texto[i])
            i += 1
    return "".join(salida)


def buscar(enmascarado: str, patron: str, desde: int = 0) -> re.Match[str] | None:
    """Primera coincidencia de `patron` (sin distinguir mayúsculas) a profundidad 0."""
    return re.compile(patron, re.IGNORECASE).search(enmascarado, desde)


def dividir_top(texto: str, separador: str = ",") -> list[str]:
    """Parte `texto` por el separador a profundidad 0, respetando cadenas y paréntesis."""
    enmascarado = enmascarar(texto)
    partes: list[str] = []
    inicio = 0
    for i, caracter in enumerate(enmascarado):
        if caracter == separador:
            partes.append(texto[inicio:i])
            inicio = i + 1
    partes.append(texto[inicio:])
    return partes


def comprobar_pendientes(script: str) -> None:
    """Rechaza las notas `// Pendiente:` del emisor: son construcciones sin equivalencia."""
    coincidencia = _PENDIENTE.search(script)
    if coincidencia:
        linea = script.count("\n", 0, coincidencia.start()) + 1
        raise SimuladorNoSoporta(f"pendiente del emisor: {coincidencia.group(0).strip()}", linea)


class _Lineas:
    """Número de línea de una posición, calculado de forma incremental."""

    def __init__(self, texto: str) -> None:
        self._texto = texto
        self._pos = 0
        self._linea = 1

    def en(self, pos: int) -> int:
        self._linea += self._texto.count("\n", self._pos, pos)
        self._pos = pos
        return self._linea


_CABECERA_CONTROL = re.compile(r"(?i)(ELSEIF|ELSE|END\s+IF|IF|FOR|NEXT)\b")


def _fin_cabecera_control(script: str, i: int) -> int | None:
    """Fin de la cabecera de control que empieza en `i` (sin el `;` final), o None.

    `IF` y `ELSEIF` terminan en su `THEN`; `ELSE`, `END IF`, `FOR` y `NEXT`, al final de la línea
    o en `;`. El emisor escribe las cabeceras sin `;`, así que sin este corte se pegarían a la
    sentencia siguiente (`control.py`, sentencias `IF … THEN`, `ELSE`, `END IF`, `FOR`, `NEXT`).
    """
    coincidencia = _CABECERA_CONTROL.match(script, i)
    if coincidencia is None:
        return None
    fin_linea = script.find("\n", i)
    if fin_linea < 0:
        fin_linea = len(script)
    if coincidencia.group(1).upper() in ("IF", "ELSEIF"):
        then = buscar(enmascarar(script[i:fin_linea]), r"\bTHEN\b")
        if then is None:
            raise SimuladorNoSoporta(f"IF sin THEN: {script[i:fin_linea].strip()!r}")
        return i + then.end()
    fin_punto = script.find(";", i)
    return min(fin_linea, fin_punto) if fin_punto >= 0 else fin_linea


def dividir_sentencias(script: str) -> list[Sentencia]:
    """Corta el script en sentencias y descarta comentarios `//` y `/* */` fuera de tokens."""
    comprobar_pendientes(script)
    lineas = _Lineas(script)
    sentencias: list[Sentencia] = []
    partes: list[str] = []
    inicio: int | None = None
    i = 0
    while i < len(script):
        if script.startswith("//", i):
            fin = script.find("\n", i)
            i = len(script) if fin < 0 else fin
            continue
        if script.startswith("/*", i):
            fin = script.find("*/", i + 2)
            if fin < 0:
                raise SimuladorNoSoporta("comentario /* sin cerrar", lineas.en(i))
            i = fin + 2
            continue
        if inicio is None and not script[i].isspace():
            fin_cabecera = _fin_cabecera_control(script, i)
            if fin_cabecera is not None:
                sentencias.append(Sentencia(script[i:fin_cabecera].strip(), lineas.en(i)))
                i = fin_cabecera
                continue
        if script[i] == ";":
            texto = "".join(partes).strip()
            if texto and inicio is not None:
                sentencias.append(Sentencia(texto, lineas.en(inicio)))
            partes, inicio = [], None
            i += 1
            continue
        if inicio is None and not script[i].isspace():
            inicio = i
        fin = saltar(script, i)
        partes.append(script[i:fin])
        i = fin
    restante = "".join(partes).strip()
    if restante:
        raise SimuladorNoSoporta("sentencia sin ';' final", lineas.en(inicio or 0))
    return sentencias
