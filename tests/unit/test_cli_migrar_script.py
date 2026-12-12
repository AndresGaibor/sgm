"""`sgm migrar --destino qlik-script`: archivos, informes, seguridad y determinismo."""

from __future__ import annotations

import hashlib
from pathlib import Path

from typer.testing import CliRunner

from sgm.cli import app

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "cpf"
runner = CliRunner()
PROGRAMA = (
    "libname imp impala dsn='x';\n"
    "proc sql;\ncreate table work.t as select ciudad, sum(saldo) as total from lib.c "
    "group by ciudad;\nquit;\n"
    "proc export data=work.t outfile='/x/t.xlsx' dbms=xlsx replace; sheet='H'; run;\n"
)


def _migrar(tmp_path: Path, programa: str = PROGRAMA, nombre: str = "prog") -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    archivo = tmp_path / f"{nombre}.sas"
    archivo.write_text(programa, encoding="utf-8")
    resultado = runner.invoke(
        app, ["migrar", str(archivo), "--destino", "qlik-script", "--out", str(tmp_path / "o")]
    )
    assert resultado.exit_code == 0, resultado.output
    return tmp_path / "o" / nombre / "qlik-script"


def test_escribe_el_qvs_los_tres_entornos_y_los_informes(tmp_path: Path) -> None:
    carpeta = _migrar(tmp_path)

    assert (carpeta / "prog.qvs").read_text(encoding="utf-8").startswith("///$tab prog")
    for entorno in ("DEV", "QA", "PROD"):
        texto = (carpeta / "comun" / f"entorno.{entorno}.qvs").read_text(encoding="utf-8")
        assert "SET vRuta_LIB = '';" in texto
    for informe in ("pendientes.md", "configuracion-pendiente.md", "decisiones-tomadas.md"):
        assert (carpeta / informe).is_file()
    assert "Q-EXCEL-COMO-CSV" in (carpeta / "pendientes.md").read_text(encoding="utf-8")
    assert '"traza"' in (carpeta / "trace.json").read_text(encoding="utf-8")


def test_una_contrasena_no_llega_a_ningun_archivo_de_salida(tmp_path: Path) -> None:
    programa = (
        "proc pwencode in='SecretoQlik123' out=work.p; run;\n"
        "libname imp impala dsn='x' user='u' password='SecretoQlik123';\n"
        "data work.a; set imp.t; run;\n"
    )

    carpeta = _migrar(tmp_path, programa, "sec")

    for archivo in carpeta.rglob("*"):
        if archivo.is_file():
            assert "SecretoQlik123" not in archivo.read_text(encoding="utf-8")


def test_un_cpf_con_varios_bloques_da_una_pestana_por_bloque(tmp_path: Path) -> None:
    resultado = runner.invoke(
        app,
        ["migrar", str(FIXTURES / "dependencias_cruzadas.cpf"), "--destino", "qlik-script",
         "--out", str(tmp_path / "o")],
    )

    assert resultado.exit_code == 0, resultado.output
    qvs = next((tmp_path / "o").rglob("*.qvs"))
    pestanas = [linea for linea in qvs.read_text(encoding="utf-8").splitlines()
                if linea.startswith("///$tab")]
    assert pestanas == ["///$tab 001 Base", "///$tab 002 Medio", "///$tab 003 Salida"]


def test_misma_entrada_mismos_bytes(tmp_path: Path) -> None:
    def huellas(base: Path) -> dict[str, str]:
        carpeta = _migrar(base)
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(carpeta.rglob("*")) if p.is_file()}

    assert huellas(tmp_path / "uno") == huellas(tmp_path / "dos")


def test_un_programa_sin_pasos_no_falla(tmp_path: Path) -> None:
    carpeta = _migrar(tmp_path, "/* nada */\n", "vacio")

    assert (carpeta / "vacio.qvs").is_file()
