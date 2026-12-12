"""Estado de una ejecución del simulador: variables, tablas, QVD en memoria y exportaciones.

Los nombres de variable y de tabla se buscan sin distinguir mayúsculas, como hace Qlik con los
nombres de variable. Cada tabla se guarda con su nombre original para los mensajes de error.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .errores import SimuladorNoSoporta
from .tablas import Tabla


@dataclass
class Estado:
    """Lo que una ejecución del script conoce en cada momento."""

    entradas: Path
    salidas: Path
    vars: dict[str, str] = field(default_factory=dict)
    tablas: dict[str, tuple[str, Tabla]] = field(default_factory=dict)
    qvd: dict[str, Tabla] = field(default_factory=dict)
    exportadas: dict[str, Tabla] = field(default_factory=dict)

    def tabla(self, nombre: str) -> Tabla:
        """Tabla cargada con ese nombre; si no existe, error (no hay tabla vacía por omisión)."""
        entrada = self.tablas.get(nombre.lower())
        if entrada is None:
            raise SimuladorNoSoporta(f"tabla {nombre!r} no cargada")
        return entrada[1]

    def guardar(self, nombre: str, tabla: Tabla) -> None:
        self.tablas[nombre.lower()] = (nombre, tabla)

    def variable(self, nombre: str) -> str:
        valor = self.vars.get(nombre.lower())
        if valor is None:
            raise SimuladorNoSoporta(f"variable {nombre!r} no definida")
        return valor
