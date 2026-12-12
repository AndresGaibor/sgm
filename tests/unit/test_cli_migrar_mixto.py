"""`sgm migrar --destino qlik-mixto`: el script se parte en tramos de DataFlow y se reenlaza."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from sgm.cli import app
from sgm.cli_migrar_entradas import DESTINOS

runner = CliRunner()
PROGRAMA = """proc sql;
  create table work.clientes as select cliente, sum(importe) as importe, activo
    from lib.origen group by cliente, activo;
quit;
data work.x;
  set work.clientes;
  where activo = 1;
  z = importe * 2;
  w = z + 1;
run;
proc sql;
  create table work.resumen as select cliente, sum(w) as total from work.x group by cliente;
quit;
"""


def test_qlik_mixto_es_un_destino_de_migrar() -> None:
    assert "qlik-mixto" in DESTINOS


def test_migrar_qlik_mixto_escribe_la_cadena_de_recarga(tmp_path: Path) -> None:
    archivo = tmp_path / "prog.sas"
    archivo.write_text(PROGRAMA, encoding="utf-8")

    resultado = runner.invoke(
        app, ["migrar", str(archivo), "--destino", "qlik-mixto", "--out", str(tmp_path / "o")]
    )

    assert resultado.exit_code == 0, resultado.output
    carpeta = tmp_path / "o" / "prog" / "qlik-mixto"
    cadena = json.loads((carpeta / "cadena.json").read_text(encoding="utf-8"))
    assert [a["tipo"] for a in cadena] == ["script", "dataflow", "script"]
    assert (carpeta / cadena[1]["archivo"]).is_file()
    assert "1 tramo(s) de DataFlow" in resultado.output
