"""Caché del análisis sintáctico por bloque de código."""

from __future__ import annotations

from pathlib import Path

from sgm.ingest import cache_bloques
from sgm.ingest.cache_bloques import analizar

BLOQUE = "data a; set b; x = 1; run;\nproc sort data=a; by x; run;\n"


def _contar(monkeypatch) -> list[int]:
    llamadas: list[int] = []
    original = cache_bloques.parse_steps

    def espia(statements):
        llamadas.append(1)
        return original(statements)

    monkeypatch.setattr(cache_bloques, "parse_steps", espia)
    return llamadas


def test_el_mismo_bloque_se_analiza_una_sola_vez(tmp_path: Path, monkeypatch) -> None:
    llamadas = _contar(monkeypatch)

    primero = analizar(BLOQUE, tmp_path)
    segundo = analizar(BLOQUE, tmp_path)

    assert len(llamadas) == 1
    assert [type(p).__name__ for p in primero] == [type(p).__name__ for p in segundo]
    assert [type(p).__name__ for p in segundo] == ["DataStep", "Proc"]


def test_un_bloque_distinto_no_reutiliza_la_entrada(tmp_path: Path, monkeypatch) -> None:
    llamadas = _contar(monkeypatch)

    analizar(BLOQUE, tmp_path)
    analizar(BLOQUE.replace("x = 1", "x = 2"), tmp_path)

    assert len(llamadas) == 2


def test_una_entrada_corrupta_se_recalcula(tmp_path: Path, monkeypatch) -> None:
    llamadas = _contar(monkeypatch)
    analizar(BLOQUE, tmp_path)
    for archivo in tmp_path.rglob("*.pkl"):
        archivo.write_bytes(b"no es pickle")

    assert [type(p).__name__ for p in analizar(BLOQUE, tmp_path)] == ["DataStep", "Proc"]
    assert len(llamadas) == 2
