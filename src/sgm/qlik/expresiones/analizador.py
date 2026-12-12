"""Analizador de expresiones SAS/SQL: texto a `arbol.Expr`.

Precedencia de SAS (lestmtsref, «SAS Expressions»; lrcon, «Operators in SAS Expressions»), de menor
a mayor: `or`, `and`, `not`, comparaciones (con `in`, `between`, `like`, `is null`), `||`, `+ -`,
`* /`, `**` y el signo. Una expresión que no se entiende lanza `ErrorAnalisis`.
"""

from __future__ import annotations

import re

from sgm.qlik.expresiones import arbol as a

_TOKEN = re.compile(
    r"""\s*(?:
      (?P<fecha>'[0-9A-Za-z]+'[dD]\b)
    | (?P<num>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)
    | (?P<str>'(?:[^']|'')*'|"(?:[^"]|"")*")
    | (?P<ref>&&?[A-Za-z_]\w*\.?)
    | (?P<id>\$?[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?(?:\.\d*(?=\s*[,)]))?)
    | (?P<op>\*\*|\|\||<>|\^=|~=|>=|<=|[=<>+\-*/|&^~(),.!])
    )""",
    re.VERBOSE,
)
_COMPARADORES = {
    "=": "=", "eq": "=", "<>": "<>", "^=": "<>", "~=": "<>", "ne": "<>",
    "<": "<", "lt": "<", "<=": "<=", "le": "<=", ">": ">", "gt": ">", ">=": ">=", "ge": ">=",
}
_PALABRAS = {"and", "or", "not", "in", "between", "like", "is", "null", "missing", "case",
             "when", "then", "else", "end", *(k for k in _COMPARADORES if k.isalpha())}


class ErrorAnalisis(Exception):
    """El texto no es una expresión que este analizador entienda."""


def _tokens(texto: str) -> list[tuple[str, str]]:
    salida: list[tuple[str, str]] = []
    pos = 0
    texto = texto.strip()
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m or m.end() == pos:
            raise ErrorAnalisis(texto[pos : pos + 12])
        pos = m.end()
        tipo = m.lastgroup or ""
        valor = m.group(tipo)
        if tipo == "id" and valor.lower() in _PALABRAS:
            tipo, valor = "kw", valor.lower()
        salida.append((tipo, valor))
    return salida


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]], sql: bool = False) -> None:
        self.t, self.i = tokens, 0
        self.sql = sql  # en PROC SQL normalizado, "a b" es un identificador y no un texto

    def _peek(self, k: int = 0) -> tuple[str, str]:
        j = self.i + k
        return self.t[j] if j < len(self.t) else ("fin", "")

    def _take(self) -> tuple[str, str]:
        tok = self._peek()
        self.i += 1
        return tok

    def _es(self, valor: str, k: int = 0) -> bool:
        tipo, v = self._peek(k)
        return tipo in {"op", "kw"} and v == valor

    def _esperar(self, valor: str) -> None:
        if not self._es(valor):
            raise ErrorAnalisis(f"se esperaba {valor}")
        self._take()

    def parse(self) -> a.Expr:
        expr = self._or()
        if self._peek()[0] != "fin":
            raise ErrorAnalisis(self._peek()[1])
        return expr

    def _or(self) -> a.Expr:
        izq = self._and()
        while self._es("or") or self._es("|") or self._es("!"):
            self._take()
            izq = a.Bin("or", izq, self._and())
        return izq

    def _and(self) -> a.Expr:
        izq = self._not()
        while self._es("and") or self._es("&"):
            self._take()
            izq = a.Bin("and", izq, self._not())
        return izq

    def _not(self) -> a.Expr:
        if self._es("not") or self._es("^") or self._es("~"):
            self._take()
            return a.Un("not", self._not())
        return self._cmp()

    def _cmp(self) -> a.Expr:
        izq = self._concat()
        while True:
            tipo, valor = self._peek()
            if tipo in {"op", "kw"} and valor in _COMPARADORES:
                self._take()
                izq = a.Bin(_COMPARADORES[valor], izq, self._concat())
                continue
            negado = False
            if self._es("not") and self._peek(1)[1] in {"in", "between", "like"}:
                self._take()
                negado = True
            if self._es("in"):
                self._take()
                izq = self._en_lista(izq, negado)
            elif self._es("between"):
                self._take()
                bajo = self._concat()
                self._esperar("and")
                izq = a.Entre(izq, bajo, self._concat(), negado)
            elif self._es("like"):
                self._take()
                izq = a.Como(izq, self._concat(), negado)
            elif self._es("is"):
                self._take()
                no = self._es("not")
                if no:
                    self._take()
                if not (self._es("null") or self._es("missing")):
                    raise ErrorAnalisis("is")
                self._take()
                izq = a.EsNulo(izq, no)
            else:
                return izq

    def _en_lista(self, izq: a.Expr, negado: bool) -> a.Expr:
        self._esperar("(")
        items: list[a.Expr] = []
        while not self._es(")"):
            if self._peek()[0] == "fin":
                raise ErrorAnalisis("(")
            if self._es(","):
                self._take()
                continue
            items.append(self._concat())
        self._take()
        if not items:
            raise ErrorAnalisis("in")
        return a.EnLista(izq, tuple(items), negado)

    def _concat(self) -> a.Expr:
        izq = self._suma()
        while self._es("||"):
            self._take()
            izq = a.Bin("||", izq, self._suma())
        return izq

    def _suma(self) -> a.Expr:
        izq = self._producto()
        while self._es("+") or self._es("-"):
            op = self._take()[1]
            izq = a.Bin(op, izq, self._producto())
        return izq

    def _producto(self) -> a.Expr:
        izq = self._potencia()
        while self._es("*") or self._es("/"):
            op = self._take()[1]
            izq = a.Bin(op, izq, self._potencia())
        return izq

    def _potencia(self) -> a.Expr:
        base = self._unario()
        if self._es("**"):
            self._take()
            return a.Bin("**", base, self._potencia())
        return base

    def _unario(self) -> a.Expr:
        if self._es("-") or self._es("+"):
            op = self._take()[1]
            return a.Un(op, self._unario())
        return self._primario()

    def _primario(self) -> a.Expr:
        tipo, valor = self._take()
        if tipo == "num":
            return a.Num(valor)
        if tipo == "str":
            if self.sql and valor[0] == '"':
                return a.Col(valor[1:-1].replace('""', '"'))
            return a.Cad(valor[1:-1].replace(valor[0] * 2, valor[0]), valor[0] == '"')
        if tipo == "fecha":
            return a.Fecha(valor[1:-2])
        if tipo == "ref":
            if valor.startswith("&&"):
                raise ErrorAnalisis(valor)
            return a.Ref(valor[1:].rstrip("."))
        if tipo == "op" and valor == ".":
            return a.Perdido()
        if tipo == "op" and valor == "(":
            expr = self._or()
            self._esperar(")")
            return expr
        if tipo == "kw" and valor == "case":
            return self._caso()
        if tipo == "kw" and valor == "null":
            return a.Perdido()
        if tipo == "kw" and valor == "missing" and self._es("("):
            return a.Llamada(valor, self._args())
        if tipo == "id":
            if self._es("("):
                return a.Llamada(valor.lower(), self._args())
            if re.search(r"\.\d*$", valor):  # formato o informat de SAS: `z5.`, `date9.`, `$sexo.`
                return a.Col(valor)
            tabla, _, nombre = valor.rpartition(".")
            return a.Col(nombre, tabla or None)
        raise ErrorAnalisis(valor)

    def _args(self) -> tuple[a.Expr, ...]:
        self._esperar("(")
        args: list[a.Expr] = []
        while not self._es(")"):
            if self._peek()[0] == "fin":
                raise ErrorAnalisis("(")
            if self._es(","):
                self._take()
                continue
            args.append(self._or())
        self._take()
        return tuple(args)

    def _caso(self) -> a.Expr:
        ramas: list[tuple[a.Expr, a.Expr]] = []
        sino: a.Expr | None = None
        while self._es("when"):
            self._take()
            cond = self._or()
            self._esperar("then")
            ramas.append((cond, self._or()))
        if self._es("else"):
            self._take()
            sino = self._or()
        self._esperar("end")
        if not ramas:
            raise ErrorAnalisis("case")
        return a.Caso(tuple(ramas), sino)


def analizar(texto: str, sql: bool = False) -> a.Expr:
    """Árbol de `texto`; lanza `ErrorAnalisis` si no se entiende por completo."""
    return _Parser(_tokens(texto), sql).parse()
