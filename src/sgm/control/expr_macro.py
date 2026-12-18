"""Expresiones de macro (`%if`, `%eval`, `%sysfunc`) a `Expr` de ControlIR.

Fuente SAS: `mcrolref.pdf`, «%EVAL Macro Function» (p. 344) para la aritmética y las
comparaciones de enteros, y «%SYSFUNC, %QSYSFUNC Macro Functions» (p. 372) para llamar funciones
de datos. `%str`/`%nrstr` solo protegen caracteres: se desenvuelven.

Lo que no se entiende (macros indirectas `&&x&i`, funciones de macro sin modelo) no se adivina:
`parse_macro_expr` devuelve `Lit(texto)` y un `Pendiente` con el código `P-MACRO-EXPR`.
"""

from __future__ import annotations

import re

from sgm.control.modelo import Bin, Call, Expr, Lit, Not, Pendiente, Var
from sgm.ir.models import Evidence

_TOKEN = re.compile(
    r"""\s*(?:
      (?P<num>\d+(?:\.\d+)?)
    | (?P<str>'(?:[^']|'')*'|"(?:[^"]|"")*")
    | (?P<ref>&&?[A-Za-z_]\w*\.?)
    | (?P<fn>%[A-Za-z_]\w*)
    | (?P<word>[A-Za-z_]\w*(?:\.\w+)*\.?)
    | (?P<op><>|\^=|~=|>=|<=|[=<>+\-*/|&^~(),])
    )""",
    re.VERBOSE,
)
_COMPARADORES = {
    "=": "=", "eq": "=", "^=": "<>", "~=": "<>", "ne": "<>", "<>": "<>",
    ">": ">", "gt": ">", "<": "<", "lt": "<", ">=": ">=", "ge": ">=", "<=": "<=", "le": "<=",
}
_ENVOLTORIOS = {"%str", "%nrstr", "%eval", "%sysevalf", "%quote", "%nrquote", "%bquote",
                "%unquote", "%nrbquote"}
# `%sysevalf(expr, conversión)` (mcrolref, p. 368): la conversión es una función de datos.
_CONVERSIONES = {"ceil": "ceil", "floor": "floor", "integer": "int"}
# Funciones de macro con la misma firma que la de datos (mcrolref, «Macro Functions»).
_FUNCIONES_MACRO = {"%upcase": "upcase", "%lowcase": "lowcase", "%length": "length",
                    "%substr": "substr", "%trim": "trim", "%left": "left", "%scan": "scan",
                    "%index": "index", "%qupcase": "upcase", "%qlowcase": "lowcase",
                    "%qsubstr": "substr", "%qtrim": "trim", "%qleft": "left", "%qscan": "scan"}


class _NoEntendido(Exception):
    pass


def _tokens(texto: str) -> list[tuple[str, str]]:
    salida: list[tuple[str, str]] = []
    pos, texto = 0, texto.strip()
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m or m.end() == pos:
            raise _NoEntendido(texto[pos:])
        pos = m.end()
        tipo = m.lastgroup or ""
        valor = m.group(tipo)
        if tipo == "word":
            valor = valor.lower()
            tipo = "op" if valor in _COMPARADORES or valor in {"and", "or", "not", "in"} else "id"
        salida.append((tipo, valor))
    return salida


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]], ev: Evidence) -> None:
        self.t, self.i, self.ev = tokens, 0, ev

    def _peek(self) -> tuple[str, str]:
        return self.t[self.i] if self.i < len(self.t) else ("fin", "")

    def _take(self) -> tuple[str, str]:
        tok = self._peek()
        self.i += 1
        return tok

    def _es(self, valor: str) -> bool:
        return self._peek()[0] == "op" and self._peek()[1] == valor

    def parse(self) -> Expr:
        expr = self._or()
        if self._peek()[0] != "fin":
            raise _NoEntendido(self._peek()[1])
        return expr

    def _or(self) -> Expr:
        izq = self._and()
        while self._es("or") or self._es("|"):
            self._take()
            izq = Bin("OR", izq, self._and(), self.ev)
        return izq

    def _and(self) -> Expr:
        izq = self._not()
        while self._es("and") or self._es("&"):
            self._take()
            izq = Bin("AND", izq, self._not(), self.ev)
        return izq

    def _not(self) -> Expr:
        if self._es("not") or self._es("^") or self._es("~"):
            self._take()
            return Not(self._not(), self.ev)
        return self._cmp()

    def _cmp(self) -> Expr:
        izq = self._suma()
        tipo, valor = self._peek()
        if tipo == "op" and valor in _COMPARADORES:
            self._take()
            if self._peek()[0] == "fin" or self._es(")"):  # `%if &x ne %then`: contra texto nulo
                return Bin(_COMPARADORES[valor], izq, Lit("", self.ev), self.ev)
            return Bin(_COMPARADORES[valor], izq, self._suma(), self.ev)
        if tipo == "op" and valor == "in":
            self._take()
            return self._in(izq)
        return izq

    def _in(self, izq: Expr) -> Expr:
        if not self._es("("):
            raise _NoEntendido("in")
        self._take()
        opciones: list[Expr] = []
        while not self._es(")"):
            if self._peek()[0] == "fin":
                raise _NoEntendido("in")
            if self._es(","):
                self._take()
                continue
            opciones.append(self._suma())
        self._take()
        if not opciones:
            raise _NoEntendido("in")
        resultado: Expr = Bin("=", izq, opciones[0], self.ev)
        for opcion in opciones[1:]:
            resultado = Bin("OR", resultado, Bin("=", izq, opcion, self.ev), self.ev)
        return resultado

    def _suma(self) -> Expr:
        izq = self._producto()
        while self._es("+") or self._es("-"):
            op = self._take()[1]
            izq = Bin(op, izq, self._producto(), self.ev)
        return izq

    def _producto(self) -> Expr:
        izq = self._unario()
        while self._es("*") or self._es("/"):
            op = self._take()[1]
            izq = Bin(op, izq, self._unario(), self.ev)
        return izq

    def _unario(self) -> Expr:
        if self._es("-"):
            self._take()
            return Bin("-", Lit(0, self.ev), self._unario(), self.ev)
        return self._primario()

    def _primario(self) -> Expr:
        tipo, valor = self._take()
        if tipo == "num":
            return Lit(float(valor) if "." in valor else int(valor), self.ev)
        if tipo == "str":
            return Lit(valor[1:-1].replace(valor[0] * 2, valor[0]), self.ev)
        if tipo == "ref":
            if valor.startswith("&&"):
                raise _NoEntendido(valor)
            return Var(valor[1:].rstrip(".").lower(), self.ev)
        if tipo == "id":
            if self._es("(") and not valor.endswith("."):
                return Call(valor, tuple(self._args()), self.ev)
            return Lit(valor, self.ev)
        if tipo == "fn":
            return self._funcion(valor.lower())
        if tipo == "op" and valor == "(":
            expr = self._or()
            if not self._es(")"):
                raise _NoEntendido("(")
            self._take()
            return expr
        raise _NoEntendido(valor)

    def _args(self) -> list[Expr]:
        if not self._es("("):
            raise _NoEntendido("(")
        self._take()
        args: list[Expr] = []
        while not self._es(")"):
            if self._peek()[0] == "fin":
                raise _NoEntendido("(")
            if self._es(","):
                self._take()
                continue
            args.append(self._or())
        self._take()
        return args

    def _funcion(self, nombre: str) -> Expr:
        args = self._args()
        if nombre in _ENVOLTORIOS and len(args) == 1:
            return args[0]
        if nombre in _FUNCIONES_MACRO:
            if not args:  # un parámetro vacío sustituido: la función de texto da texto vacío
                args = [Lit("", self.ev)]
            return Call(_FUNCIONES_MACRO[nombre], tuple(args), self.ev)
        if nombre == "%superq" and len(args) == 1 and isinstance(args[0], Lit) \
                and isinstance(args[0].value, str):
            return Var(args[0].value.lower(), self.ev)
        if nombre == "%sysevalf" and len(args) == 2 and isinstance(args[1], Lit) \
                and str(args[1].value).lower() in _CONVERSIONES:
            return Call(_CONVERSIONES[str(args[1].value).lower()], (args[0],), self.ev)
        if nombre in {"%sysfunc", "%qsysfunc"} and len(args) == 2 and isinstance(args[0], Call):
            return Call("put", (args[0], args[1]), self.ev)  # el segundo es el formato
        if nombre in {"%sysfunc", "%qsysfunc"} and len(args) > 2 and isinstance(args[0], Call):
            raise _NoEntendido(nombre)
        if nombre in {"%sysfunc", "%qsysfunc"} and args and isinstance(args[0], Call):
            return args[0]
        if nombre in {"%sysfunc", "%qsysfunc"} and args and isinstance(args[0], Lit):
            return Call(str(args[0].value).lower(), tuple(args[1:]), self.ev)
        raise _NoEntendido(nombre)


def parse_macro_expr(texto: str, ev: Evidence) -> tuple[Expr, Pendiente | None]:
    """Convierte el texto de una condición o expresión de macro; ver el docstring del módulo."""
    try:
        return _Parser(_tokens(texto), ev).parse(), None
    except (_NoEntendido, ValueError):
        pendiente = Pendiente(
            texto.strip(), "P-MACRO-EXPR", "expresión de macro sin modelo en ControlIR", ev
        )
        return Lit(texto.strip(), ev), pendiente
