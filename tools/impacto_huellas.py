"""Huellas de archivos y claves de impacto por módulo, con el análisis cacheado en disco."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_grafo  # noqa: E402
from impacto_grafo import Analisis  # noqa: E402

CACHE_IMPACTO = REPO / ".cache" / "impacto"
VERSION_ANALISIS = 1
RAICES_PY = ("src/", "tools/", "tests/")


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, check=False)


def _sha1(archivo: Path) -> str:
    return hashlib.sha1(archivo.read_bytes()).hexdigest()


def archivos_y_huellas(repo: Path = REPO) -> dict[str, str]:
    """Ruta posix -> huella, para lo versionado más los cambios y archivos sin versionar."""
    lista = _git(repo, "ls-files", "-s", "-z")
    if lista.returncode != 0:
        raise RuntimeError(lista.stderr.decode("utf-8", "replace").strip() or "git ls-files falló")
    huellas: dict[str, str] = {}
    for entrada in lista.stdout.decode("utf-8", "replace").split("\0"):
        if not entrada:
            continue
        datos, _, ruta = entrada.partition("\t")
        huellas[ruta] = datos.split()[1]
    estado = _git(
        repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"
    )
    if estado.returncode != 0:
        raise RuntimeError(estado.stderr.decode("utf-8", "replace").strip() or "git status falló")
    for entrada in estado.stdout.decode("utf-8", "replace").split("\0"):
        if len(entrada) < 4:
            continue
        codigo, ruta = entrada[:2], entrada[3:]
        archivo = repo / ruta
        if "D" in codigo or not archivo.is_file():
            huellas.pop(ruta, None)
        else:
            huellas[ruta] = _sha1(archivo)
    return huellas


def _leer_cache(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(datos, dict) or datos.get("version") != VERSION_ANALISIS:
        return {}
    return datos.get("archivos", {})


def _escribir_atomico(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")
    temporal.write_text(texto, encoding="utf-8")
    temporal.replace(ruta)


def analisis_cacheado(
    repo: Path, huellas: dict[str, str], cache: Path
) -> dict[str, Analisis]:
    """Análisis de cada `.py`; solo se reanaliza el archivo cuya huella cambió."""
    ruta_cache = cache / "analisis.json"
    previo = _leer_cache(ruta_cache)
    nuevo: dict[str, dict] = {}
    resultado: dict[str, Analisis] = {}
    for ruta, huella in huellas.items():
        if not ruta.endswith(".py") or not ruta.startswith(RAICES_PY):
            continue
        entrada = previo.get(ruta)
        if not entrada or entrada.get("huella") != huella:
            texto = (repo / ruta).read_text(encoding="utf-8", errors="replace")
            datos = impacto_grafo.analizar(ruta, texto)
            entrada = {
                "huella": huella,
                "importa": list(datos.importa),
                "literales": list(datos.literales),
            }
        nuevo[ruta] = entrada
        resultado[impacto_grafo.nombre_modulo(ruta)] = Analisis(
            tuple(entrada["importa"]), tuple(entrada["literales"])
        )
    if nuevo != previo:
        _escribir_atomico(
            ruta_cache, json.dumps({"version": VERSION_ANALISIS, "archivos": nuevo})
        )
    return resultado


@dataclass
class Grafo:
    """Dependencias de los módulos del repo y la huella de cada cierre."""

    huellas: dict[str, str]
    rutas: dict[str, str]
    deps: dict[str, set[str]]
    digest_citas: dict[str, str] = field(default_factory=dict)

    @classmethod
    def construir(cls, repo: Path = REPO, cache: Path = CACHE_IMPACTO) -> Grafo:
        huellas = archivos_y_huellas(repo)
        analisis = analisis_cacheado(repo, huellas, cache)
        rutas = {
            impacto_grafo.nombre_modulo(r): r
            for r in huellas
            if r.endswith(".py") and r.startswith(RAICES_PY)
        }
        deps = impacto_grafo.dependencias(analisis, rutas)
        citado = impacto_grafo.citas(
            huellas, {m: a.literales for m, a in analisis.items()}
        )
        digest = {
            modulo: hashlib.sha1(
                "\n".join(sorted(f"{a}:{huellas[a]}" for a in archivos)).encode()
            ).hexdigest()
            for modulo, archivos in citado.items()
        }
        return cls(huellas, rutas, deps, digest)

    def huella_de(self, raices: Iterable[str]) -> str:
        """Huella del cierre de las raíces: archivos importados y datos que citan."""
        lineas = []
        for modulo in impacto_grafo.cierre(raices, self.deps):
            ruta = self.rutas.get(modulo)
            if ruta is None:
                continue
            lineas.append(f"{ruta}:{self.huellas[ruta]}:{self.digest_citas.get(modulo, '')}")
        return hashlib.sha256("\n".join(sorted(lineas)).encode()).hexdigest()
