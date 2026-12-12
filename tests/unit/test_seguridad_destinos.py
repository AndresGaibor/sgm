"""Ninguna contraseña en claro llega a un archivo de salida, en ningún destino de `sgm migrar`.

Los valores son ficticios. La prueba recorre todos los archivos generados (texto o binario) y falla
si el valor aparece en cualquiera; antes exige que la salida exista, para no pasar en vacío.
"""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from sgm.cli import app

runner = CliRunner()
CONTRASENA_PWENCODE = "ContrasenaFicticia123"
CONTRASENA_LIBNAME = "ClaveFicticia456"
PROGRAMA = (
    f"%let pass={CONTRASENA_LIBNAME};\n"
    f"proc pwencode in='{CONTRASENA_PWENCODE}' out=work.p; run;\n"
    f"libname imp odbc dsn='origen' user='usuario' password='{CONTRASENA_LIBNAME}';\n"
    "proc sql;\n"
    "create table work.t as select ciudad, sum(saldo) as total from imp.cuentas group by ciudad;\n"
    "quit;\n"
    "proc export data=work.t outfile='/salida/t.xlsx' dbms=xlsx replace; sheet='H'; run;\n"
)


def _cpf(*codigos: str) -> str:
    """Un CPF mínimo con un paso de código por cada texto SAS dado."""
    return json.dumps(
        {
            "version": 2,
            "type": "job",
            "id": "raiz",
            "steps": [
                {"id": f"s{i}", "type": "code", "parameters": {"code": codigo}}
                for i, codigo in enumerate(codigos)
            ],
            "ports": [],
            "connectors": [],
        }
    )


def _archivos_con_valor(carpeta: Path) -> list[Path]:
    """Archivos de `carpeta` que contienen alguna de las contraseñas, en bytes."""
    valores = (CONTRASENA_PWENCODE.encode(), CONTRASENA_LIBNAME.encode())
    return [
        archivo
        for archivo in carpeta.rglob("*")
        if archivo.is_file() and any(v in archivo.read_bytes() for v in valores)
    ]


def _numero_de_archivos(carpeta: Path) -> int:
    return sum(1 for archivo in carpeta.rglob("*") if archivo.is_file())


def test_talend_no_escribe_contrasenas_en_claro(tmp_path: Path) -> None:
    programa = tmp_path / "seguro.sas"
    programa.write_text(PROGRAMA, encoding="utf-8")
    salida = tmp_path / "salida"

    resultado = runner.invoke(app, ["migrar", str(programa), "--out", str(salida)])

    assert resultado.exit_code == 0, resultado.output
    assert _numero_de_archivos(salida) > 0
    assert _archivos_con_valor(salida) == []


def test_qlik_dataflow_no_escribe_contrasenas_en_claro(tmp_path: Path) -> None:
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "seguro.cpf").write_text(_cpf(PROGRAMA), encoding="utf-8")
    salida = tmp_path / "salida"

    resultado = runner.invoke(
        app, ["migrar", str(entrada), "--destino", "qlik-dataflow", "--out", str(salida)]
    )

    assert resultado.exit_code == 0, resultado.output
    assert _numero_de_archivos(salida) > 0
    assert _archivos_con_valor(salida) == []


def test_qlik_script_no_escribe_contrasenas_en_claro_desde_un_cpf(tmp_path: Path) -> None:
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "seguro.cpf").write_text(_cpf(PROGRAMA), encoding="utf-8")
    salida = tmp_path / "salida"

    resultado = runner.invoke(
        app, ["migrar", str(entrada), "--destino", "qlik-script", "--out", str(salida)]
    )

    assert resultado.exit_code == 0, resultado.output
    assert _numero_de_archivos(salida) > 0
    assert _archivos_con_valor(salida) == []
