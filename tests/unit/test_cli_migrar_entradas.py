"""`sgm migrar` acepta `.cpf`, `.zip` y carpetas, y reparte por destino."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from typer.testing import CliRunner

from sgm.cli import app

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "cpf"
runner = CliRunner()


def test_un_cpf_se_migra_a_talend_por_omision(tmp_path: Path) -> None:
    resultado = runner.invoke(
        app, ["migrar", str(FIXTURES / "dependencias_cruzadas.cpf"), "--out", str(tmp_path / "o")]
    )

    assert resultado.exit_code == 0, resultado.output
    assert "Job(s)" in resultado.output
    assert list((tmp_path / "o").rglob("pendientes.md"))


def test_un_zip_con_versiones_migra_solo_la_ultima_familia(tmp_path: Path) -> None:
    archivo = tmp_path / "P.zip"
    texto = (FIXTURES / "importa_csv.cpf").read_text(encoding="utf-8")
    with zipfile.ZipFile(archivo, "w") as z:
        z.writestr("u/proc.cpf", texto.replace('"id": "raiz"', '"modified": 2, "id": "raiz"'))
        z.writestr("u/proc_v1.cpf", texto.replace('"id": "raiz"', '"modified": 1, "id": "raiz"'))

    resultado = runner.invoke(app, ["migrar", str(archivo), "--out", str(tmp_path / "o")])

    assert resultado.exit_code == 0, resultado.output
    assert "1 programa(s)" in resultado.output
    assert "1 versión(es) anterior(es) omitida(s)" in resultado.output
    todas = runner.invoke(
        app, ["migrar", str(archivo), "--familias", "todas", "--out", str(tmp_path / "t")]
    )
    assert "2 programa(s)" in todas.output


def test_destino_qlik_dataflow_sobre_una_carpeta_de_cpf(tmp_path: Path) -> None:
    carpeta = tmp_path / "entrada"
    shutil.copytree(FIXTURES, carpeta)

    resultado = runner.invoke(
        app, ["migrar", str(carpeta), "--destino", "qlik-dataflow", "--out", str(tmp_path / "o")]
    )

    assert resultado.exit_code == 0, resultado.output
    assert "proyectos" in resultado.output
    assert (tmp_path / "o" / "informe.json").is_file()


def test_destino_desconocido_se_rechaza(tmp_path: Path) -> None:
    resultado = runner.invoke(
        app, ["migrar", str(FIXTURES / "subflujo.cpf"), "--destino", "inventado"]
    )

    assert resultado.exit_code != 0


def test_externos_aportan_la_macro_que_el_proyecto_no_define(tmp_path: Path) -> None:
    programa = tmp_path / "p.sas"
    programa.write_text("%carga;\n", encoding="utf-8")
    externos = tmp_path / "ext"
    externos.mkdir()
    (externos / "lib.sas").write_text(
        "%macro carga;\ndata a; set b; run;\n%mend carga;\n", encoding="utf-8"
    )

    sin = runner.invoke(app, ["migrar", str(programa), "--out", str(tmp_path / "s")])
    con = runner.invoke(
        app, ["migrar", str(programa), "--externos", str(externos), "--out", str(tmp_path / "c")]
    )

    assert sin.exit_code == 0 and con.exit_code == 0, con.output
    assert "MACRO_NO_EXPANDIDA" in (tmp_path / "s" / "p" / "pendientes.md").read_text("utf-8") or (
        "no se pudo expandir" in (tmp_path / "s" / "p" / "pendientes.md").read_text("utf-8")
    )
    assert "no se pudo expandir" not in (tmp_path / "c" / "p" / "pendientes.md").read_text("utf-8")
