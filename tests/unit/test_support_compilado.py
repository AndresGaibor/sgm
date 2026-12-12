"""`memo` y `carpeta` calculan una vez por clave y entregan copias independientes."""

from __future__ import annotations

from tests.support import compilado


def _aislar(monkeypatch, tmp_path):
    monkeypatch.setattr(compilado, "huella_compilador", lambda: "h")
    monkeypatch.setattr(compilado, "RAIZ_CACHE", tmp_path / "c")


def test_memo_calcula_una_vez_y_entrega_copias(monkeypatch, tmp_path):
    _aislar(monkeypatch, tmp_path)
    llamadas = []

    def calcular():
        llamadas.append(1)
        return {"a": [1]}

    primero = compilado.memo("n", ("x",), calcular)
    primero["a"].append(2)
    segundo = compilado.memo("n", ("x",), calcular)
    assert segundo == {"a": [1]} and len(llamadas) == 1
    compilado.memo("n", ("otra",), calcular)
    assert len(llamadas) == 2


def test_carpeta_genera_una_vez_y_copia_siempre(monkeypatch, tmp_path):
    _aislar(monkeypatch, tmp_path)
    llamadas = []

    def generar(destino):
        llamadas.append(1)
        (destino / "sub").mkdir()
        (destino / "sub" / "f.txt").write_text("x")

    for n in (1, 2):
        d = compilado.carpeta("k", 1, generar, tmp_path / f"d{n}")
        assert (d / "sub" / "f.txt").read_text() == "x"
    assert len(llamadas) == 1
