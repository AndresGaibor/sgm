"""Modelo inmutable de control y orquestación compartido por los destinos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias

from sgm.ir.models import Evidence

OPERADORES_BINARIOS = frozenset(
    {"+", "-", "*", "/", "=", "<>", "<", "<=", ">", ">=", "AND", "OR", "||"}
)


@dataclass(frozen=True)
class Expr:
    """Base de expresiones; cada subclase declara su `evidence` al final."""


@dataclass(frozen=True)
class Lit(Expr):
    value: str | int | float | None
    evidence: Evidence


@dataclass(frozen=True)
class Var(Expr):
    name: str
    evidence: Evidence


@dataclass(frozen=True)
class Call(Expr):
    fn: str
    args: tuple[Expr, ...]
    evidence: Evidence


@dataclass(frozen=True)
class Bin(Expr):
    op: str
    left: Expr
    right: Expr
    evidence: Evidence

    def __post_init__(self) -> None:
        if self.op not in OPERADORES_BINARIOS:
            raise ValueError(f"operador ControlIR desconocido: {self.op}")


@dataclass(frozen=True)
class Not(Expr):
    e: Expr
    evidence: Evidence


@dataclass(frozen=True)
class Plantilla:
    partes: tuple[str | Var, ...]
    evidence: Evidence


@dataclass(frozen=True)
class Bloque:
    cuerpo: tuple[Nodo, ...]
    evidence: Evidence


@dataclass(frozen=True)
class AsignarVar:
    nombre: str
    valor: Expr | Plantilla
    alcance: Literal["global", "local"]
    evidence: Evidence


@dataclass(frozen=True)
class VarDesdeDatos:
    nombre: str
    operador: str
    columna: str
    modo: Literal["primera", "ultima", "lista"]
    separador: str | None
    evidence: Evidence


@dataclass(frozen=True)
class Si:
    cond: Expr
    entonces: Bloque
    sino: Bloque | None
    evidence: Evidence


@dataclass(frozen=True)
class Repetir:
    var: str
    desde: Expr
    hasta: Expr
    paso: Expr
    cuerpo: Bloque
    evidence: Evidence


@dataclass(frozen=True)
class RepetirMientras:
    cond: Expr
    cuerpo: Bloque
    hasta: bool
    evidence: Evidence


@dataclass(frozen=True)
class PasoDatos:
    operadores: tuple[str, ...]
    evidence: Evidence


@dataclass(frozen=True)
class SqlMotor:
    motor: str
    sql: Plantilla
    salida: str | None
    devuelve_filas: bool
    evidence: Evidence


@dataclass(frozen=True)
class Llamar:
    rutina: str
    argumentos: tuple[tuple[str, Expr | Plantilla], ...]
    definida: bool
    evidence: Evidence


@dataclass(frozen=True)
class Incluir:
    archivo: str
    resuelto: bool
    evidence: Evidence


@dataclass(frozen=True)
class ComandoSistema:
    texto: str
    tipo: Literal["x", "pipe", "systask"]
    evidence: Evidence


@dataclass(frozen=True)
class Notificar:
    params_redactados: dict[str, str]
    evidence: Evidence


@dataclass(frozen=True)
class Transferir:
    tabla: str
    direccion: Literal["upload", "download"]
    evidence: Evidence


@dataclass(frozen=True)
class Abortar:
    codigo: int | None
    motivo: str
    evidence: Evidence


@dataclass(frozen=True)
class EjecucionDinamica:
    operador: str
    columna_codigo: str
    evidence: Evidence


@dataclass(frozen=True)
class Configuracion:
    texto: str
    evidence: Evidence


@dataclass(frozen=True)
class Pendiente:
    texto: str
    codigo: str
    motivo: str
    evidence: Evidence


Nodo: TypeAlias = (
    Bloque
    | AsignarVar
    | VarDesdeDatos
    | Si
    | Repetir
    | RepetirMientras
    | PasoDatos
    | SqlMotor
    | Llamar
    | Incluir
    | ComandoSistema
    | Notificar
    | Transferir
    | Abortar
    | EjecucionDinamica
    | Configuracion
    | Pendiente
)

__all__ = [
    "Abortar", "AsignarVar", "Bin", "Bloque", "Call", "ComandoSistema", "Configuracion",
    "EjecucionDinamica", "Expr", "Incluir", "Llamar", "Lit", "Nodo", "Notificar", "Not",
    "PasoDatos", "Pendiente", "Plantilla", "Repetir", "RepetirMientras", "Si", "SqlMotor",
    "Transferir", "Var", "VarDesdeDatos",
]
