"""Expansión de `$(nombre)` y `$(=expresión)` en el texto de una sentencia.

Referencia: `dollar-sign-expansion.md`. La expansión es textual y ocurre al ejecutar cada
sentencia, así que un `FOR` o un `LET` cambian lo que expanden las sentencias siguientes. Una
variable no definida es error, no texto vacío.
"""

from __future__ import annotations

from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import evaluar
from .expresion import parsear
from .lexico import saltar
from .tablas import formatear


def expandir(texto: str, estado: Estado) -> str:
    partes: list[str] = []
    i = 0
    while True:
        inicio = texto.find("$(", i)
        if inicio < 0:
            partes.append(texto[i:])
            return "".join(partes)
        partes.append(texto[i:inicio])
        fin = _cierre(texto, inicio + 2)
        partes.append(_valor(texto[inicio + 2 : fin], estado))
        i = fin + 1


def _cierre(texto: str, inicio: int) -> int:
    """Índice del `)` que cierra el `$(` cuyo contenido empieza en `inicio`."""
    j = inicio
    while j < len(texto) and texto[j] != ")":
        j = saltar(texto, j)
    if j >= len(texto):
        raise SimuladorNoSoporta(f"$( sin cerrar cerca de {texto[inicio:inicio + 30]!r}")
    return j


def _valor(contenido: str, estado: Estado) -> str:
    if contenido.startswith("="):
        valor = evaluar(parsear(expandir(contenido[1:], estado)), None, None, estado)
        return formatear(valor) or ""
    return estado.variable(contenido.strip())
