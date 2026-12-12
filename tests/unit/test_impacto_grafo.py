"""Grafo de impacto: dependencias, clausura y datos citados."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_grafo as g  # noqa: E402


def _deps(fuentes: dict[str, str]):
    rutas = {g.nombre_modulo(r): r for r in fuentes}
    analisis = {g.nombre_modulo(r): g.analizar(r, t) for r, t in fuentes.items()}
    return rutas, analisis, g.dependencias(analisis, rutas)


def test_nombre_modulo():
    assert g.nombre_modulo("src/sgm/ir/x.py") == "sgm.ir.x"
    assert g.nombre_modulo("src/sgm/ir/__init__.py") == "sgm.ir"
    assert g.nombre_modulo("tools/ci.py") == "tools.ci"


def test_import_relativo_y_suelto_y_literales():
    _, _, deps = _deps(
        {
            "src/sgm/a.py": "from . import b\n",
            "src/sgm/b.py": "",
            "tools/validacion.py": "",
            "tools/corpus.py": "",
            "tests/unit/test_x.py": (
                'import validacion\nX = ["sgm.b", "tools/corpus.py"]\n'
            ),
            "tests/conftest.py": "",
        }
    )
    assert "sgm.b" in deps["sgm.a"]
    assert {"tools.validacion", "sgm.b", "tools.corpus", "tests.conftest"} <= deps[
        "tests.unit.test_x"
    ]


def test_clausura_transitiva():
    deps = {"a": {"b"}, "b": {"c"}, "c": set()}
    assert g.cierre(["a"], deps) == {"a", "b", "c"}


def test_citas():
    lit = {
        "tests.unit.test_a": ['"x"', "r.yaml", "corpus", "PROGRESS.md"],
        "sgm.mod": ["corpus"],
    }
    res = g.citas(["rules/r.yaml", "tests/corpus/x.sas"], lit)
    assert res["tests.unit.test_a"] == {"rules/r.yaml", "tests/corpus/x.sas"}
    assert "sgm.mod" not in res


def test_docstring_no_cita():
    a = g.analizar("tests/unit/t.py", '"""Mira PROGRESS.md\nlinea"""\nx = 1\n')
    assert "PROGRESS.md" not in " ".join(a.literales)
