"""Bloques de control del script: `IF … THEN / ELSE / END IF` y `FOR … TO … STEP … / NEXT`.

Referencias: `if.md` (condición: un valor NULL cuenta como falso; supuesto del simulador) y
`for.md` (límites evaluados una vez al entrar; `STEP` por omisión 1; cero iteraciones si el
límite ya está pasado). Las ramas se ejecutan de forma recursiva con la misma función de
sentencias simples que recibe el módulo como parámetro, para no importar `sentencias`.

Lo que no se soporta lanza `SimuladorNoSoporta`: `ELSEIF`, `FOR EACH`, `DO`/`LOOP`, `SUB` y
aperturas sin cierre o cierres sin apertura.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal

from .errores import SimuladorNoSoporta
from .estado import Estado
from .evaluar import evaluar
from .expresion import parsear
from .lexico import Sentencia
from .tablas import formatear, numero, verdad
from .variables import expandir

_IF = re.compile(r"(?i)^IF\s+(.+?)\s+THEN$")
_ELSE = re.compile(r"(?i)^ELSE$")
_END_IF = re.compile(r"(?i)^END\s+IF$")
_FOR = re.compile(
    r"(?i)^FOR\s+(\w+)\s*=\s*(.+?)\s+TO\s+(.+?)(?:\s+STEP\s+(.+?))?$",
)
_NEXT = re.compile(r"(?i)^NEXT(?:\s+(\w+))?$")
_NO_SOPORTADO = re.compile(r"(?i)^(ELSEIF\b|FOR\s+EACH\b|DO\b|LOOP\b|SUB\b)")
_ABRE_IF = re.compile(r"(?i)^IF\b")
Simple = Callable[[Sentencia, Estado], None]


def _tipo_apertura(sentencia: Sentencia) -> str | None:
    """`IF`, `FOR` o None si la sentencia no abre un bloque. Lanza en lo no soportado."""
    texto = sentencia.texto.strip()
    if _NO_SOPORTADO.match(texto):
        raise SimuladorNoSoporta(f"control no soportado: {texto[:40]!r}", sentencia.linea)
    if _ABRE_IF.match(texto):
        if not _IF.match(texto):
            raise SimuladorNoSoporta(f"IF sin THEN: {texto[:40]!r}", sentencia.linea)
        return "IF"
    if _FOR.match(texto):
        return "FOR"
    return None


def _bloque(sentencias: list[Sentencia], i: int) -> tuple[int | None, int]:
    """Índice del `ELSE` de nivel superior (o None) y del cierre del bloque que abre `i`."""
    pila = [_tipo_apertura(sentencias[i])]
    else_idx: int | None = None
    for j in range(i + 1, len(sentencias)):
        sentencia = sentencias[j]
        texto = sentencia.texto.strip()
        apertura = _tipo_apertura(sentencia)
        if apertura is not None:
            pila.append(apertura)
        elif _ELSE.match(texto) and len(pila) == 1:
            if pila[0] != "IF" or else_idx is not None:
                raise SimuladorNoSoporta("ELSE fuera de un IF", sentencia.linea)
            else_idx = j
        elif _END_IF.match(texto):
            if pila.pop() != "IF":
                raise SimuladorNoSoporta("END IF sin IF", sentencia.linea)
            if not pila:
                return else_idx, j
        elif _NEXT.match(texto):
            if pila.pop() != "FOR":
                raise SimuladorNoSoporta("NEXT sin FOR", sentencia.linea)
            if not pila:
                return else_idx, j
    raise SimuladorNoSoporta("bloque de control sin cierre", sentencias[i].linea)


def _es_cierre(texto: str) -> bool:
    return bool(_ELSE.match(texto) or _END_IF.match(texto) or _NEXT.match(texto))


def _valor(expresion: str, estado: Estado, linea: int) -> object:
    """Evalúa una expresión de control (sin fila): los campos de tabla no están disponibles aquí."""
    try:
        return evaluar(parsear(expandir(expresion, estado)), None, None, estado)
    except SimuladorNoSoporta as error:
        raise SimuladorNoSoporta(error.motivo, linea) from error


def _si(sentencias: list[Sentencia], i: int, estado: Estado, simple: Simple) -> int:
    cabecera = sentencias[i]
    condicion = _IF.match(cabecera.texto.strip())
    if condicion is None:
        raise SimuladorNoSoporta("IF sin THEN", cabecera.linea)
    else_idx, cierre = _bloque(sentencias, i)
    fin_entonces = else_idx if else_idx is not None else cierre
    if verdad(_valor(condicion.group(1), estado, cabecera.linea)):
        ejecutar(sentencias[i + 1 : fin_entonces], estado, simple)
    elif else_idx is not None:
        ejecutar(sentencias[else_idx + 1 : cierre], estado, simple)
    return cierre + 1


def _entero_o_numero(texto: str, estado: Estado, linea: int, nombre: str) -> Decimal:
    valor = numero(_valor(texto, estado, linea))
    if valor is None:
        raise SimuladorNoSoporta(f"{nombre} del FOR no es numérico", linea)
    return valor


def _para(sentencias: list[Sentencia], i: int, estado: Estado, simple: Simple) -> int:
    cabecera = sentencias[i]
    partes = _FOR.match(cabecera.texto.strip())
    if partes is None:
        raise SimuladorNoSoporta("FOR no reconocido", cabecera.linea)
    variable = partes.group(1).lower()
    desde = _entero_o_numero(partes.group(2), estado, cabecera.linea, "inicio")
    hasta = _entero_o_numero(partes.group(3), estado, cabecera.linea, "fin")
    paso = (
        _entero_o_numero(partes.group(4), estado, cabecera.linea, "paso")
        if partes.group(4) is not None
        else Decimal(1)
    )
    if paso == 0:
        raise SimuladorNoSoporta("FOR con STEP 0", cabecera.linea)
    else_idx, cierre = _bloque(sentencias, i)
    cierre_texto = _NEXT.match(sentencias[cierre].texto.strip())
    if cierre_texto is None or (
        cierre_texto.group(1) is not None and cierre_texto.group(1).lower() != variable
    ):
        raise SimuladorNoSoporta("NEXT no coincide con la variable del FOR", cabecera.linea)
    if else_idx is not None:
        raise SimuladorNoSoporta("ELSE dentro de un FOR", cabecera.linea)
    cuerpo = sentencias[i + 1 : cierre]
    actual = desde
    while (actual <= hasta) if paso > 0 else (actual >= hasta):
        estado.vars[variable] = formatear(actual) or ""
        ejecutar(cuerpo, estado, simple)
        actual = actual + paso
    return cierre + 1


def ejecutar(sentencias: list[Sentencia], estado: Estado, simple: Simple) -> None:
    """Ejecuta una lista de sentencias, abriendo y cerrando bloques de control por el camino."""
    i = 0
    while i < len(sentencias):
        sentencia = sentencias[i]
        apertura = _tipo_apertura(sentencia)
        if apertura == "IF":
            i = _si(sentencias, i, estado, simple)
        elif apertura == "FOR":
            i = _para(sentencias, i, estado, simple)
        elif _es_cierre(sentencia.texto.strip()):
            raise SimuladorNoSoporta("cierre de bloque sin apertura", sentencia.linea)
        else:
            simple(sentencia, estado)
            i += 1
