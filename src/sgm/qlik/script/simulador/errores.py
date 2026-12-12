"""Errores del simulador de scripts Qlik.

Toda construcción fuera del subconjunto conocido lanza `SimuladorNoSoporta`: el oráculo prefiere
fallar a producir un resultado falso.
"""


class SimuladorNoSoporta(Exception):
    """Construcción Qlik fuera del subconjunto que el simulador ejecuta con página verificada."""

    def __init__(self, motivo: str, linea: int | None = None) -> None:
        self.motivo = motivo
        self.linea = linea
        prefijo = f"línea {linea}: " if linea is not None else ""
        super().__init__(f"{prefijo}{motivo}")
