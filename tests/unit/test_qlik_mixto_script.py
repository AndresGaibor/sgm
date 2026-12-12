"""Modo mixto: el script se corta en los tramos que ejecuta DataFlow y se reenlaza por QVD."""

from __future__ import annotations

import json
from pathlib import Path

from sgm.qlik.mixto import migrar_mixto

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


def _lectura(carpeta: Path, nombre: str) -> str:
    return (carpeta / nombre).read_text(encoding="utf-8")


def test_el_mixto_parte_el_script_con_un_tramo_de_dataflow_entre_dos_partes(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=3)

    cadena = json.loads(_lectura(resultado.carpeta, "cadena.json"))
    assert [a["tipo"] for a in cadena] == ["script", "dataflow", "script"]
    assert (resultado.carpeta / cadena[1]["archivo"]).is_file()
    assert [a["archivo"] for a in cadena if a["tipo"] == "script"] == [
        "programa.parte1.qvs",
        "programa.parte2.qvs",
    ]


def test_la_parte_inicial_guarda_en_qvd_la_entrada_del_tramo(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=3)

    parte1 = _lectura(resultado.carpeta, "programa.parte1.qvs")
    assert "STORE [clientes] INTO [$(vRutaPuentes)/puente1/entrada_clientes.qvd] (qvd);" in parte1
    assert "* 2" not in parte1


def test_la_parte_final_recarga_desde_qvd_lo_que_escribe_dataflow(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=3)

    parte2 = _lectura(resultado.carpeta, "programa.parte2.qvs")
    assert "[x]:\nNoConcatenate\nLOAD * FROM [$(vRutaPuentes)/puente1/salida_x.qvd] (qvd);" in parte2
    assert "RESIDENT [x]" in parte2


def test_el_agregado_posterior_al_tramo_encuentra_su_entrada_sin_pendientes(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=3)

    parte2 = _lectura(resultado.carpeta, "programa.parte2.qvs")
    assert "Pendiente" not in parte2
    assert "Sum([w]) AS [total]" in parte2


def test_cada_parte_arranca_con_el_entorno_que_necesita_el_script(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=3)

    for parte in ("programa.parte1.qvs", "programa.parte2.qvs"):
        assert "$(Must_Include=lib://sgm_config/entorno.qvs);" in _lectura(
            resultado.carpeta, parte)


def test_un_tramo_por_debajo_del_umbral_no_se_corta(tmp_path):
    resultado = migrar_mixto(PROGRAMA, "programa", tmp_path, umbral=4)

    cadena = json.loads(_lectura(resultado.carpeta, "cadena.json"))
    assert [a["tipo"] for a in cadena] == ["script"]
    assert not list(resultado.carpeta.glob("*.dfw"))
