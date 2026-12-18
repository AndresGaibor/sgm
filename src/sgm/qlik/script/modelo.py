"""Modelo del script de Qlik: secciones, sentencias y su estado de traducción."""

from __future__ import annotations

from dataclasses import dataclass, field

from sgm.ir.models import Evidence

ESTADOS = ("soportado", "parcial", "reemplazado", "pendiente")


@dataclass(frozen=True)
class Sentencia:
    """Una sentencia del script con su origen SAS y su estado.

    `texto` es Qlik ya formateado. Un `pendiente` lleva `codigo` y `motivo`, y `sas` con el texto
    SAS original (el escritor lo deja comentado). `config` es la nota que el informe
    `configuracion-pendiente.md` debe dar al usuario.
    """

    texto: str
    evidencia: Evidence | None = None
    estado: str = "soportado"
    codigo: str | None = None
    motivo: str | None = None
    sas: str | None = None
    config: str | None = None
    sangria: int = 0  # nivel de anidamiento dentro de IF/FOR/DO/SUB

    def __post_init__(self) -> None:
        if self.estado not in ESTADOS:
            raise ValueError(f"estado de sentencia desconocido: {self.estado}")


@dataclass
class Seccion:
    nombre: str
    sentencias: list[Sentencia] = field(default_factory=list)


@dataclass
class Programa:
    """Lo que el emisor entrega: secciones del script y lo que el usuario debe configurar."""

    nombre: str
    secciones: list[Seccion] = field(default_factory=list)
    conexiones: dict[str, str] = field(default_factory=dict)  # variable -> descripción
    rutas: dict[str, str] = field(default_factory=dict)  # variable -> descripción
    decisiones: list[str] = field(default_factory=list)
    validacion: list[str] = field(default_factory=list)  # hallazgos de bloques del validador
    puentes: list[dict] = field(default_factory=list)  # cortes del modo mixto (ver puentes.py)
    # tablas que un paso pendiente debía crear: ninguna sentencia las crea
    tablas_pendientes: set[str] = field(default_factory=set)

    def sentencias(self) -> list[Sentencia]:
        return [s for seccion in self.secciones for s in seccion.sentencias]
