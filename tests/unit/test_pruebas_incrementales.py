"""Decisión de qué módulos correr y cuáles quedan verdes (funciones puras)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import pruebas_incrementales as p  # noqa: E402

AHORA = datetime(2026, 1, 2, tzinfo=UTC)
CLAVES = {"tests/a.py": "1", "tests/b.py": "2"}


def _cache(**extra):
    base = {
        "version": p.VERSION, "sal": "s", "completa": AHORA.isoformat(),
        "modulos": dict(CLAVES),
    }
    return {**base, **extra}


def test_decidir_completa():
    assert p.decidir("s", CLAVES, {}, AHORA, False)[0] == "completa"
    assert p.decidir("otra", CLAVES, _cache(), AHORA, False)[0] == "completa"
    vieja = _cache(completa=(AHORA - timedelta(hours=25)).isoformat())
    assert p.decidir("s", CLAVES, vieja, AHORA, False)[0] == "completa"
    assert p.decidir("s", CLAVES, _cache(), AHORA, True)[0] == "completa"


def test_decidir_incremental():
    modo, correr, _ = p.decidir("s", {**CLAVES, "tests/b.py": "3"}, _cache(), AHORA, False)
    assert (modo, correr) == ("incremental", ["tests/b.py"])


def test_verdes():
    sel = ["tests/a.py", "tests/b.py", "tests/c.py", "tests/d.py"]
    reg = {
        "fallidas": ["tests/a.py::t1", "tests/b.py::t2"],
        "modulos_con_error": ["tests/c.py"],
    }
    rein = {"corridas": ["tests/b.py::t2"], "fallidas": []}
    assert p.verdes(sel, reg, rein, 1) == {"tests/b.py", "tests/d.py"}
    rein2 = {"corridas": ["tests/b.py::t2"], "fallidas": ["tests/b.py::t2"]}
    assert "tests/b.py" not in p.verdes(sel, reg, rein2, 1)
    assert p.verdes(sel, reg, None, 2) == set()


def test_actualizar_incremental():
    cache = _cache(modulos={"tests/a.py": "1", "tests/b.py": "2", "tests/viejo.py": "9"})
    nueva = p.actualizar_cache(cache, "s", "incremental", ["tests/b.py"], CLAVES, set(), AHORA)
    assert nueva["modulos"] == {"tests/a.py": "1"}
