"""Simulador independiente de scripts `.qvs`: oráculo sin Qlik para el anillo B del corpus.

Ejecuta solo el subconjunto de Qlik Script que emite sgm (LOAD, RESIDENT, JOIN, Concatenate,
WHERE, GROUP BY, ORDER BY, DISTINCT, STORE, SET, LET, IF, FOR, Peek, NoOfRows…). Cada regla cita su
página en `docs/referencia/qlik/`. No importa código del emisor: solo consume el texto del script.

Toda construcción fuera de ese subconjunto lanza `SimuladorNoSoporta`; nunca se ignora.
"""

from __future__ import annotations

import re
from pathlib import Path

from .bloques import ejecutar
from .errores import SimuladorNoSoporta
from .estado import Estado
from .lexico import comprobar_pendientes, dividir_sentencias
from .sentencias import ejecutar_simple
from .tablas import Tabla

__all__ = ["SimuladorNoSoporta", "simular"]

_RUTA_VARIABLE = re.compile(r"\$\((vRuta_\w+)\)", re.IGNORECASE)


def simular(script: str, entradas: Path, salidas: Path) -> dict[str, Tabla]:
    """Ejecuta el `.qvs` y devuelve cada tabla exportada con `STORE`, por nombre base.

    `entradas` contiene los CSV que el script lee con `FROM [$(vRuta_…)/archivo.csv]`; `salidas`
    recibe los CSV que el script escribe con `STORE … (txt)`. Las claves del resultado son el
    nombre base en minúsculas, sin extensión, tanto para `txt` como para `qvd`.
    """
    comprobar_pendientes(script)
    estado = Estado(entradas=entradas, salidas=salidas)
    for nombre in sorted({m.group(1) for m in _RUTA_VARIABLE.finditer(script)}):
        estado.vars[nombre.lower()] = ""
    ejecutar(dividir_sentencias(script), estado, ejecutar_simple)
    return dict(estado.exportadas)
