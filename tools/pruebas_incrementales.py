"""Corre solo los módulos de prueba cuyas entradas cambiaron desde su último verde.

Uso:
    uv run python tools/pruebas_incrementales.py             lo afectado
    uv run python tools/pruebas_incrementales.py --listar    dice qué correría, sin correr
    uv run python tools/pruebas_incrementales.py --completo  toda la suite, sin caché

La suite es completa si no hay caché, si cambió la sal (`pyproject.toml`, `uv.lock` o estas
herramientas) o si la última completa tiene más de 24 h. Un módulo rojo nunca queda en la caché.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_grafo  # noqa: E402
import impacto_huellas  # noqa: E402

CACHE = REPO / ".cache" / "pruebas"
RESULTADOS = CACHE / "resultados.json"
VIGENCIA_COMPLETA = timedelta(hours=24)
MAX_REINTENTO = 20
WORKERS = 8
VERSION = 1
ARCHIVOS_DE_SAL = (
    "pyproject.toml",
    "uv.lock",
    "tools/impacto_grafo.py",
    "tools/impacto_huellas.py",
    "tools/pruebas_registro.py",
    "tools/pruebas_incrementales.py",
)


def modulos_de_prueba(huellas: dict[str, str]) -> list[str]:
    return sorted(
        r for r in huellas
        if r.startswith("tests/") and r.endswith(".py") and Path(r).name.startswith("test_")
    )


def sal(huellas: dict[str, str]) -> str:
    partes = [str(VERSION), sys.version, sys.platform]
    partes += [f"{r}:{huellas.get(r, '')}" for r in ARCHIVOS_DE_SAL]
    return hashlib.sha256("\n".join(partes).encode()).hexdigest()


def decidir(
    sal_actual: str, claves: dict[str, str], cache: dict, ahora: datetime, completo: bool
) -> tuple[str, list[str], str]:
    """(modo, módulos a correr, motivo)."""
    todas = sorted(claves)
    completa = cache.get("completa") if cache else None
    if completo:
        return "completa", todas, "pedida con --completo"
    if not cache or cache.get("version") != VERSION:
        return "completa", todas, "no hay caché"
    if cache.get("sal") != sal_actual:
        return "completa", todas, "cambió la sal (dependencias o herramienta)"
    if completa is None or ahora - datetime.fromisoformat(completa) > VIGENCIA_COMPLETA:
        return "completa", todas, "la última suite completa tiene más de 24 h"
    previos = cache.get("modulos", {})
    pendientes = [r for r in todas if previos.get(r) != claves[r]]
    return "incremental", pendientes, f"{len(pendientes)} módulos con entradas cambiadas"


def verdes(
    seleccion: list[str], registro: dict, reintento: dict | None, codigo: int
) -> set[str]:
    """Módulos de la selección sin fallos sin perdonar ni error de colección."""
    if codigo in (2, 3, 4):
        return set()
    perdonadas: set[str] = set()
    if reintento:
        perdonadas = set(reintento.get("corridas", [])) - set(reintento.get("fallidas", []))
    fallidas = [f for f in registro.get("fallidas", []) if f not in perdonadas]
    con_error = set(registro.get("modulos_con_error", []))
    return {
        ruta
        for ruta in seleccion
        if ruta not in con_error and not any(f.startswith(ruta + "::") for f in fallidas)
    }


def actualizar_cache(
    cache: dict, sal_actual: str, modo: str, seleccion: list[str],
    claves: dict[str, str], ok: set[str], ahora: datetime,
) -> dict:
    """Cache nueva: guarda los verdes, quita los rojos y las rutas desaparecidas."""
    modulos = {} if modo == "completa" else dict(cache.get("modulos", {}))
    for ruta in seleccion:
        modulos.pop(ruta, None)
    for ruta in ok:
        modulos[ruta] = claves[ruta]
    modulos = {r: c for r, c in modulos.items() if r in claves}
    completa = ahora.isoformat() if modo == "completa" else cache.get("completa")
    return {"version": VERSION, "sal": sal_actual, "completa": completa, "modulos": modulos}


def _leer(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return datos if isinstance(datos, dict) else {}


def _escribir(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")
    temporal.write_text(json.dumps(datos, indent=1), encoding="utf-8")
    temporal.replace(ruta)


def _pytest(args: list[str], registro: Path) -> tuple[int, str]:
    registro.unlink(missing_ok=True)
    comando = [sys.executable, "-m", "pytest", "-q", *args, "-p", "tools.pruebas_registro"]
    proceso = subprocess.Popen(
        comando, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace",
        env={**os.environ, "SGM_REGISTRO_PRUEBAS": str(registro)},
    )
    ultima = ""
    assert proceso.stdout is not None
    for linea in proceso.stdout:
        print(linea, end="", flush=True)
        if linea.strip():
            ultima = linea.strip()
    return proceso.wait(), ultima


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--completo", action="store_true")
    parser.add_argument("--listar", action="store_true")
    parser.add_argument("--workers", type=int, default=WORKERS)
    args = parser.parse_args(argv)

    grafo = impacto_huellas.Grafo.construir()
    modulos = modulos_de_prueba(grafo.huellas)
    sal_actual = sal(grafo.huellas)
    claves = {
        ruta: hashlib.sha256(
            (sal_actual + grafo.huella_de([impacto_grafo.nombre_modulo(ruta)])).encode()
        ).hexdigest()
        for ruta in modulos
    }
    cache = _leer(RESULTADOS)
    ahora = datetime.now(UTC)
    modo, seleccion, motivo = decidir(sal_actual, claves, cache, ahora, args.completo)
    print(f"[pruebas] {modo}: {motivo}")
    total = len(modulos)
    if args.listar:
        print("\n".join(seleccion))
        return 0
    if not seleccion:
        print(f"incremental: 0 de {total} módulos, {total} en caché; nada que correr")
        return 0

    ruta_args = [] if modo == "completa" else seleccion
    paralelo = ["-n", str(args.workers)] if len(seleccion) > 8 else []
    registro_ruta = CACHE / "registro.json"
    codigo, ultima = _pytest(["--ff", *paralelo, *ruta_args], registro_ruta)
    registro = _leer(registro_ruta)

    reintento = None
    fallidas = registro.get("fallidas", [])
    if codigo == 1 and 1 <= len(fallidas) <= MAX_REINTENTO:
        ruta_reintento = CACHE / "registro-reintento.json"
        _, ultima_r = _pytest(["-n0", "--lf", "--lfnf=none"], ruta_reintento)
        reintento = _leer(ruta_reintento)
        print(f"[pruebas] reintento en serie de {len(fallidas)} fallidas: {ultima_r}")

    ok = verdes(seleccion, registro, reintento, codigo) if registro else set()
    if codigo not in (2, 3, 4):
        _escribir(
            RESULTADOS,
            actualizar_cache(cache, sal_actual, modo, seleccion, claves, ok, ahora),
        )
    rojos = [r for r in seleccion if r not in ok]
    print(
        f"{modo}: {len(seleccion)} de {total} módulos, "
        f"{total - len(seleccion)} en caché; {ultima}"
    )
    if codigo in (2, 3, 4):
        return codigo
    return 1 if rojos else 0


if __name__ == "__main__":
    raise SystemExit(main())
