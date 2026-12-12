"""El plugin de registro anota fallidas, corridas y errores de colección."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_registro_en_un_proyecto_aparte(tmp_path: Path):
    (tmp_path / "test_a.py").write_text(
        "def test_bien():\n    pass\n\ndef test_mal():\n    assert False\n"
    )
    (tmp_path / "test_b.py").write_text("def (:\n")
    salida = tmp_path / "r.json"
    env = {**os.environ, "PYTHONPATH": str(REPO), "SGM_REGISTRO_PRUEBAS": str(salida)}
    subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
            "--continue-on-collection-errors", "--rootdir", str(tmp_path), "-p", "tools.pruebas_registro", str(tmp_path),
        ],
        cwd=tmp_path, env=env, capture_output=True, check=False,
    )
    datos = json.loads(salida.read_text(encoding="utf-8"))
    assert any(n.endswith("test_a.py::test_mal") for n in datos["fallidas"])
    assert any(n.endswith("test_a.py::test_bien") for n in datos["corridas"])
    assert any(n.endswith("test_b.py") for n in datos["modulos_con_error"])
