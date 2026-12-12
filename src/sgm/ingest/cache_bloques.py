"""Caché en disco del análisis sintáctico de un bloque de código SAS.

Los proyectos reales repiten bloques completos (el 71 % de los bloques de la muestra está
repetido). `analizar` guarda el resultado de `parse_steps` por bloque; la clave es el SHA-1 del
texto exacto del bloque, el hash de `rules/` y `env/`, la versión de sgm y el de los módulos del
frontend (un cambio en cualquier clase de paso invalida la entrada).

Solo se cachea el análisis sintáctico: la expansión de macros depende del proyecto entero.
La clave usa el texto exacto y no el normalizado: minúsculas y espacios alterarían literales y
números de línea del resultado.
"""

from __future__ import annotations

import hashlib
import os
import pickle
from functools import lru_cache
from pathlib import Path

from sgm.cache import rules_hash
from sgm.frontend.lexer import split_statements
from sgm.frontend.steps import parse_steps

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


@lru_cache(maxsize=1)
def _huella() -> str:
    """Hash de lo que cambia el resultado además del bloque; se calcula una vez por proceso."""
    digest = hashlib.sha1(rules_hash().encode("utf-8"))
    for path in sorted(FRONTEND_DIR.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _ruta(texto: str, directorio: Path) -> Path:
    clave = hashlib.sha1(_huella().encode("utf-8") + texto.encode("utf-8")).hexdigest()
    return directorio / clave[:2] / f"{clave}.pkl"


def analizar(texto: str, directorio: Path) -> list[object]:
    """Pasos del frontend para `texto`, leídos de la caché o calculados y guardados."""
    ruta = _ruta(texto, directorio)
    if ruta.is_file():
        try:
            return pickle.loads(ruta.read_bytes())  # noqa: S301 - caché propia, no entrada externa
        except Exception:
            pass  # entrada ilegible: se recalcula y se reemplaza
    pasos, _ = parse_steps(split_statements(texto))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")
    temporal.write_bytes(pickle.dumps(pasos, protocol=pickle.HIGHEST_PROTOCOL))
    temporal.replace(ruta)
    return pasos
