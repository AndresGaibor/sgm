"""Árbol de una expresión SAS o SQL de PROC SQL, previo a su traducción a Qlik."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Num:
    valor: str


@dataclass(frozen=True)
class Cad:
    valor: str
    interpolada: bool = False  # comillas dobles: SAS resuelve `&x` dentro


@dataclass(frozen=True)
class Fecha:
    """Literal de fecha SAS `'01JAN2020'd`."""

    valor: str


@dataclass(frozen=True)
class Col:
    nombre: str
    tabla: str | None = None


@dataclass(frozen=True)
class Ref:
    """Referencia `&nombre` a una macrovariable que sobrevive a la expansión."""

    nombre: str


@dataclass(frozen=True)
class Perdido:
    """El faltante numérico de SAS (`.`)."""


@dataclass(frozen=True)
class Llamada:
    nombre: str  # en minúsculas
    args: tuple[Expr, ...]


@dataclass(frozen=True)
class Bin:
    op: str  # + - * / ** || = <> < <= > >= and or
    izq: Expr
    der: Expr


@dataclass(frozen=True)
class Un:
    op: str  # not, -, +
    e: Expr


@dataclass(frozen=True)
class Caso:
    ramas: tuple[tuple[Expr, Expr], ...]
    sino: Expr | None


@dataclass(frozen=True)
class EnLista:
    e: Expr
    items: tuple[Expr, ...]
    negado: bool = False


@dataclass(frozen=True)
class Entre:
    e: Expr
    bajo: Expr
    alto: Expr
    negado: bool = False


@dataclass(frozen=True)
class Como:
    e: Expr
    patron: Expr
    negado: bool = False


@dataclass(frozen=True)
class EsNulo:
    e: Expr
    negado: bool = False


Expr = (
    Num | Cad | Fecha | Col | Ref | Perdido | Llamada | Bin | Un | Caso | EnLista | Entre | Como
    | EsNulo
)
