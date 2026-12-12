"""Familias de versiones de proyectos: clave, última versión y desempate."""

from __future__ import annotations

from sgm.ingest.familias import agrupar, clave_familia
from sgm.ingest.lote import Entry


def _entrada(nombre: str, modificado: int | None) -> Entry:
    texto = "{}" if modificado is None else f'{{"modified": {modificado}}}'
    return Entry(nombre, "memoria", texto=texto)


def test_clave_ignora_sufijos_de_version_acentos_y_mayusculas() -> None:
    assert clave_familia("Área/Proceso_v2.cpf") == clave_familia("area/proceso.cpf")
    assert clave_familia("a/Carga _aut.cpf") == clave_familia("a/carga.cpf")
    assert clave_familia("a/uno.cpf") != clave_familia("a/dos.cpf")


def test_gana_la_version_con_modified_mayor() -> None:
    antigua = _entrada("a/p_v1.cpf", 100)
    nueva = _entrada("a/p.cpf", 200)

    [familia] = agrupar([nueva, antigua])

    assert familia.ultima is nueva
    assert familia.omitidas == (antigua,)


def test_empate_prefiere_la_ruta_fuera_de_versiones_anteriores() -> None:
    vieja = _entrada("a/versión anterior/p.cpf", 100)
    vigente = _entrada("a/p.cpf", 100)

    [familia] = agrupar([vieja, vigente])

    assert familia.ultima is vigente


def test_sin_modified_gana_el_nombre_mayor_y_el_orden_es_estable() -> None:
    uno, dos = _entrada("a/p_v1.cpf", None), _entrada("a/p_v2.cpf", None)
    otro = _entrada("b/q.cpf", None)

    familias = agrupar([otro, uno, dos])

    assert [f.ultima.name for f in familias] == ["a/p_v2.cpf", "b/q.cpf"]
