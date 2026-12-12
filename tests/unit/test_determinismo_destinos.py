"""C5: la misma entrada produce los mismos bytes en cada destino de `sgm migrar`.

Se migra dos veces a carpetas distintas y se compara el SHA-256 de cada archivo generado, por
ruta relativa. La prueba exige que la salida exista, para no dar por buena una comparación vacía.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sgm.cli import app

runner = CliRunner()
PROGRAMA = (
    "libname imp odbc dsn='origen' user='usuario' password='ClaveFicticia456';\n"
    "proc sql;\n"
    "create table work.t as select ciudad, sum(saldo) as total from imp.cuentas group by ciudad;\n"
    "quit;\n"
    "data work.a; set work.t; if total > 10 then marca = 1; run;\n"
    "proc export data=work.a outfile='/salida/a.xlsx' dbms=xlsx replace; sheet='H'; run;\n"
)


def _cpf(codigo: str) -> str:
    return json.dumps(
        {
            "version": 2,
            "type": "job",
            "id": "raiz",
            "steps": [{"id": "s0", "type": "code", "parameters": {"code": codigo}}],
            "ports": [],
            "connectors": [],
        }
    )


def _huellas(carpeta: Path) -> dict[str, str]:
    """SHA-256 de cada archivo bajo `carpeta`, indexado por ruta relativa con barras `/`."""
    return {
        archivo.relative_to(carpeta).as_posix(): hashlib.sha256(archivo.read_bytes()).hexdigest()
        for archivo in sorted(carpeta.rglob("*"))
        if archivo.is_file()
    }


def _entrada(tmp_path: Path, destino: str) -> Path:
    if destino == "talend":
        archivo = tmp_path / "det.sas"
        archivo.write_text(PROGRAMA, encoding="utf-8")
        return archivo
    carpeta = tmp_path / "entrada"
    carpeta.mkdir()
    (carpeta / "det.cpf").write_text(_cpf(PROGRAMA), encoding="utf-8")
    return carpeta


@pytest.mark.parametrize("destino", ["talend", "qlik-script", "qlik-dataflow"])
def test_dos_ejecuciones_producen_los_mismos_bytes(tmp_path: Path, destino: str) -> None:
    entrada = _entrada(tmp_path, destino)
    huellas = []
    for ejecucion in ("primera", "segunda"):
        salida = tmp_path / ejecucion
        resultado = runner.invoke(
            app, ["migrar", str(entrada), "--destino", destino, "--out", str(salida)]
        )
        assert resultado.exit_code == 0, resultado.output
        huellas.append(_huellas(salida))

    assert huellas[0], "la migración no generó ningún archivo"
    assert huellas[0] == huellas[1]
