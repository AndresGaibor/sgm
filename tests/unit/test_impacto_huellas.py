"""Huellas por archivo y por cierre de módulo, sobre un repo git temporal."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_grafo  # noqa: E402
import impacto_huellas as h  # noqa: E402


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.email=a@b", "-c", "user.name=a", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "src" / "sgm").mkdir(parents=True)
    (tmp_path / "rules").mkdir()
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "src/sgm/a.py").write_text("from sgm import b\n")
    (tmp_path / "src/sgm/b.py").write_text("X = 1\n")
    (tmp_path / "src/sgm/ajeno.py").write_text("Y = 1\n")
    (tmp_path / "rules/r.yaml").write_text("a: 1\n")
    (tmp_path / "tests/unit/test_a.py").write_text(
        'import sgm.a\nR = "rules/r.yaml"\n'
    )
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "x")
    return tmp_path


def _huella(repo: Path, cache: Path) -> str:
    return h.Grafo.construir(repo, cache).huella_de(["tests.unit.test_a"])


def test_cambios_sin_versionar_y_borrados(repo: Path):
    antes = h.archivos_y_huellas(repo)
    (repo / "src/sgm/b.py").write_text("X = 2\n")
    (repo / "nuevo.txt").write_text("n")
    (repo / "rules/r.yaml").unlink()
    despues = h.archivos_y_huellas(repo)
    assert despues["src/sgm/b.py"] != antes["src/sgm/b.py"]
    assert "nuevo.txt" in despues
    assert "rules/r.yaml" not in despues


def test_huella_del_cierre(repo: Path, tmp_path_factory):
    cache = tmp_path_factory.mktemp("cache")
    base = _huella(repo, cache)
    (repo / "src/sgm/ajeno.py").write_text("Y = 2\n")
    assert _huella(repo, cache) == base
    (repo / "src/sgm/b.py").write_text("X = 2\n")
    cambiada = _huella(repo, cache)
    assert cambiada != base
    (repo / "rules/r.yaml").write_text("a: 2\n")
    assert _huella(repo, cache) != cambiada


def test_segundo_analisis_no_reanaliza(repo: Path, tmp_path_factory, monkeypatch):
    cache = tmp_path_factory.mktemp("cache")
    huellas = h.archivos_y_huellas(repo)
    h.analisis_cacheado(repo, huellas, cache)
    llamadas = []
    original = impacto_grafo.analizar
    monkeypatch.setattr(
        impacto_grafo, "analizar", lambda *a: llamadas.append(a) or original(*a)
    )
    h.analisis_cacheado(repo, huellas, cache)
    assert llamadas == []
