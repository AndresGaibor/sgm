"""Cobertura por destino (criterio C1): clasificación, integridad de la tabla declarada y CLI."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from sgm.cli import app
from sgm.cobertura import (
    DESTINOS,
    ESTADOS,
    Construccion,
    clasificar,
    informe,
    tabla_declarada,
)
from sgm.compile import ROOT_DIR

CONSTRUCCIONES = [
    Construccion("procs-usados", "sort", "PROC SORT", "proc.pdf, p. 2460", "reconocida"),
    Construccion("procs-usados", "delete", "PROC DELETE", "proc.pdf, p. 837", "reconocida"),
]


def test_construccion_no_declarada_queda_sin_equivalente():
    filas = clasificar(CONSTRUCCIONES, declaradas={})
    assert [f.estado for f in filas] == ["sin equivalente", "sin equivalente"]
    assert all("sin tratamiento declarado" in f.nota for f in filas)


def test_construccion_declarada_toma_su_estado_y_su_nota():
    declaradas = {("procs-usados", "sort"): ("parcial", "orden sin faltantes", "x.py")}
    filas = {f.id: f for f in clasificar(CONSTRUCCIONES, declaradas)}
    assert filas["sort"].estado == "parcial"
    assert filas["sort"].nota == "orden sin faltantes"
    assert filas["sort"].evidencia == "x.py"
    assert filas["delete"].estado == "sin equivalente"


def test_estado_fuera_de_la_lista_cerrada_se_rechaza():
    declaradas = {("procs-usados", "sort"): ("casi", "nota", "x.py")}
    with pytest.raises(ValueError, match="estado"):
        clasificar(CONSTRUCCIONES, declaradas)


def test_tablas_declaradas_solo_citan_construcciones_que_existen():
    catalogo = {(c.catalogo, c.id) for c in _todas_las_construcciones()}
    for destino in DESTINOS:
        if destino == "qlik-mixto":
            continue
        for clave, (estado, nota, evidencia) in tabla_declarada(destino, ROOT_DIR).items():
            assert clave in catalogo, f"{destino}: {clave} no está en ningún catálogo"
            assert estado in ESTADOS and nota.strip()
            assert (ROOT_DIR / evidencia).is_file(), f"{destino}: evidencia {evidencia} no existe"


def test_cada_fila_del_informe_tiene_estado_valido_y_cita_de_fuente():
    for destino in DESTINOS:
        if destino == "qlik-mixto":
            continue
        filas = informe(destino, ROOT_DIR).filas
        assert filas, destino
        for fila in filas:
            assert fila.estado in ESTADOS
            assert fila.fuente.strip()


def test_qlik_mixto_hereda_la_cobertura_del_script():
    mixto = informe("qlik-mixto", ROOT_DIR)
    script = informe("qlik-script", ROOT_DIR)
    assert [(f.id, f.estado) for f in mixto.filas] == [(f.id, f.estado) for f in script.filas]
    assert "qlik-script" in mixto.nota


def test_cli_escribe_el_informe_con_los_recuentos_de_la_tabla(tmp_path: Path):
    res = CliRunner().invoke(
        app, ["cobertura", "--destino", "qlik-script", "--salida", str(tmp_path)]
    )
    assert res.exit_code == 0, res.output
    texto = (tmp_path / "cobertura-qlik-script.md").read_text(encoding="utf-8")
    rep = informe("qlik-script", ROOT_DIR)
    for estado in ESTADOS:
        cuenta = sum(1 for f in rep.filas if f.estado == estado)
        assert f"| {estado} | {cuenta} |" in texto
    assert "PROC SORT" in texto


def test_cli_rechaza_un_destino_desconocido(tmp_path: Path):
    res = CliRunner().invoke(app, ["cobertura", "--destino", "sap", "--salida", str(tmp_path)])
    assert res.exit_code != 0


def _todas_las_construcciones() -> list[Construccion]:
    from sgm.cobertura import construcciones_disponibles

    return construcciones_disponibles(ROOT_DIR)
