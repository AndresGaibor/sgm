"""Valida el catálogo Qlik contra la referencia versionada."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "rules" / "qlik" / "catalogo"
REFERENCE = ROOT / "docs" / "referencia" / "qlik"


def _catalogs() -> list[dict]:
    return [yaml.safe_load(path.read_text(encoding="utf-8")) for path in sorted(CATALOG.glob("*.yaml"))]


def test_catalogos_qlik_tienen_esquema_comun_y_ids_unicos() -> None:
    catalogs = _catalogs()
    ids = [entry["id"] for catalog in catalogs for entry in catalog["entries"]]

    assert len(ids) == len(set(ids))
    assert {catalog["kind"] for catalog in catalogs} == {"catalogo-qlik"}
    assert all(catalog["version"] == 1 for catalog in catalogs)


def test_cada_fuente_qlik_existe_y_contexto_es_valido() -> None:
    allowed = {"script", "dataflow"}
    for catalog in _catalogs():
        for entry in catalog["entries"]:
            assert (REFERENCE / entry["fuente"]).is_file(), entry["fuente"]
            assert set(entry["contexto"]) <= allowed
            assert entry["estado"] in {"usada", "no_usada", "prohibida"}


def test_rangemin_queda_solo_en_script() -> None:
    entry = next(
        entry
        for catalog in _catalogs()
        for entry in catalog["entries"]
        if entry["id"] == "rangemin"
    )
    assert entry["contexto"] == ["script"]
