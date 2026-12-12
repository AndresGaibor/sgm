"""Analizador de expresiones Qlik ya expandidas, a un árbol de tuplas.

Nodos: `("lit", valor)`, `("campo", nombre)`, `("neg", e)`, `("no", e)`, `("op", op, izq, der)` y
`("llamada", nombre, args)`. Precedencia (`docs/referencia/qlik/conditional-functions.md` y la
página de operadores de script): or < and < not < comparación < `&` < `+ -` < `* /` < unario `-`.
"""

from __future__ import annotations

import re
from decimal import Decimal

from .errores import SimuladorNoSoporta

_TOKEN = re.compile(
    r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<cad>'(?:[^']|'')*')|(?P<campo>\[[^\]]*\])"
    r"|(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<op><>|<=|>=|[=<>+\-*/&(),]))"
)
_PALABRAS = frozenset({"and", "or", "not"})
_COMPARACION = ("=", "<>", "<", "<=", ">", ">=")


def _tokenizar(texto: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while True:
        coincidencia = _TOKEN.match(texto, pos)
        if coincidencia is None:
            resto = texto[pos:].strip()
            if not resto:
                return tokens
            raise SimuladorNoSoporta(f"expresión no reconocida: {resto[:40]!r}")
        clave = coincidencia.lastgroup or ""
        tokens.append((clave, coincidencia.group(clave)))
        pos = coincidencia.end()


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self._tokens = tokens
        self._i = 0

    @property
    def posicion(self) -> int:
        return self._i

    def _mirar(self) -> tuple[str, str] | None:
        return self._tokens[self._i] if self._i < len(self._tokens) else None

    def _es(self, valor: str) -> bool:
        token = self._mirar()
        return token is not None and token[0] in ("op", "id") and token[1].lower() == valor

    def _esperar(self, valor: str) -> None:
        if not self._es(valor):
            raise SimuladorNoSoporta(f"se esperaba {valor!r} en la expresión")
        self._i += 1

    def expresion(self) -> tuple:
        izq = self._y()
        while self._es("or"):
            self._i += 1
            izq = ("op", "or", izq, self._y())
        return izq

    def _y(self) -> tuple:
        izq = self._no()
        while self._es("and"):
            self._i += 1
            izq = ("op", "and", izq, self._no())
        return izq

    def _no(self) -> tuple:
        if self._es("not"):
            self._i += 1
            return ("no", self._no())
        return self._comparacion()

    def _comparacion(self) -> tuple:
        izq = self._concatenacion()
        token = self._mirar()
        if token is not None and token[0] == "op" and token[1] in _COMPARACION:
            self._i += 1
            return ("op", token[1], izq, self._concatenacion())
        return izq

    def _concatenacion(self) -> tuple:
        izq = self._suma()
        while self._es("&"):
            self._i += 1
            izq = ("op", "&", izq, self._suma())
        return izq

    def _suma(self) -> tuple:
        izq = self._producto()
        while self._es("+") or self._es("-"):
            op = self._mirar()[1]  # type: ignore[index]
            self._i += 1
            izq = ("op", op, izq, self._producto())
        return izq

    def _producto(self) -> tuple:
        izq = self._unario()
        while self._es("*") or self._es("/"):
            op = self._mirar()[1]  # type: ignore[index]
            self._i += 1
            izq = ("op", op, izq, self._unario())
        return izq

    def _unario(self) -> tuple:
        if self._es("-"):
            self._i += 1
            return ("neg", self._unario())
        return self._primario()

    def _primario(self) -> tuple:
        token = self._mirar()
        if token is None:
            raise SimuladorNoSoporta("expresión incompleta")
        clave, valor = token
        self._i += 1
        if clave == "num":
            return ("lit", Decimal(valor))
        if clave == "cad":
            return ("lit", valor[1:-1].replace("''", "'"))
        if clave == "campo":
            return ("campo", valor[1:-1])
        if clave == "op" and valor == "(":
            interior = self.expresion()
            self._esperar(")")
            return interior
        if clave == "id" and valor.lower() not in _PALABRAS:
            if self._es("("):
                return self._llamada(valor.lower())
            return ("campo", valor)
        raise SimuladorNoSoporta(f"token no esperado en la expresión: {valor!r}")

    def _llamada(self, nombre: str) -> tuple:
        self._esperar("(")
        args: list[tuple] = []
        if not self._es(")"):
            args.append(self.expresion())
            while self._es(","):
                self._i += 1
                args.append(self.expresion())
        self._esperar(")")
        return ("llamada", nombre, tuple(args))


def parsear(texto: str) -> tuple:
    """Árbol de la expresión. Lanza `SimuladorNoSoporta` si no está completa o no se reconoce."""
    tokens = _tokenizar(texto)
    if not tokens:
        raise SimuladorNoSoporta("expresión vacía")
    parser = _Parser(tokens)
    arbol = parser.expresion()
    if parser.posicion != len(tokens):
        raise SimuladorNoSoporta(f"expresión no reconocida tras {tokens[parser.posicion][1]!r}")
    return arbol
