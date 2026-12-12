"""Reutiliza entre módulos y corridas lo que cuesta compilar `client_large.sas`.

La clave incluye la huella de todo lo que el compilador puede leer (`src/`, `rules/`, `schemas/`,
`env/`, `decisiones/`): si algo de eso cambia, se recalcula.
"""

from __future__ import annotations

import hashlib
import os
import pickle
import shutil
import sys
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import TypeVar

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_huellas  # noqa: E402

T = TypeVar("T")
RAIZ_CACHE = REPO / ".cache" / "pruebas"
PREFIJOS = ("src/", "rules/", "schemas/", "env/", "decisiones/")


@lru_cache(maxsize=1)
def huella_compilador() -> str:
    huellas = impacto_huellas.archivos_y_huellas(REPO)
    lineas = sorted(f"{r}:{h}" for r, h in huellas.items() if r.startswith(PREFIJOS))
    return hashlib.sha256("\n".join(lineas).encode()).hexdigest()


def _clave(nombre: str, entradas: object) -> str:
    texto = "\0".join((huella_compilador(), nombre, repr(entradas)))
    return hashlib.sha256(texto.encode()).hexdigest()


def memo(nombre: str, entradas: object, calcular: Callable[[], T]) -> T:
    """Resultado de `calcular()` reutilizado en disco; siempre devuelve una copia nueva."""
    carpeta = RAIZ_CACHE / "memo" / nombre
    clave = _clave(nombre, entradas)
    archivo = carpeta / f"{clave}.pkl"
    try:
        return pickle.loads(archivo.read_bytes())
    except (OSError, pickle.UnpicklingError, EOFError):
        pass
    datos = pickle.dumps(calcular())
    carpeta.mkdir(parents=True, exist_ok=True)
    temporal = carpeta / f"{clave}.{os.getpid()}.tmp"
    temporal.write_bytes(datos)
    temporal.replace(archivo)
    for hermano in carpeta.glob("*.pkl"):
        if hermano != archivo:
            try:
                hermano.unlink()
            except OSError:
                pass
    return pickle.loads(datos)


def carpeta(
    nombre: str, entradas: object, generar: Callable[[Path], None], destino: Path
) -> Path:
    """Árbol de archivos generado una vez y copiado a `destino` en cada llamada."""
    base = RAIZ_CACHE / "carpetas" / nombre
    cache = base / _clave(nombre, entradas)
    if not cache.is_dir():
        temporal = base / f"{cache.name}.{os.getpid()}.tmp"
        shutil.rmtree(temporal, ignore_errors=True)
        temporal.mkdir(parents=True)
        generar(temporal)
        try:
            temporal.rename(cache)
        except OSError:
            shutil.rmtree(temporal, ignore_errors=True)
        for hermano in base.iterdir():
            if hermano.is_dir() and hermano != cache and not hermano.name.endswith(".tmp"):
                shutil.rmtree(hermano, ignore_errors=True)
    shutil.copytree(cache, destino, dirs_exist_ok=True)
    return destino
