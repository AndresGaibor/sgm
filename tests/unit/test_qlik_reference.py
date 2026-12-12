"""Contratos puros de la referencia Qlik versionada."""

from __future__ import annotations

from pathlib import Path

from tools.referencia.qlik_descargar import _texto_principal, escribir_indice
from tools.referencia.qlik_fuentes import FUENTES


def test_fuentes_qlik_tienen_slugs_unicos_y_contexto() -> None:
    slugs = [fuente.slug for fuente in FUENTES]
    assert len(slugs) == len(set(slugs))
    assert all(fuente.url.startswith("https://help.qlik.com/") for fuente in FUENTES)
    assert all(fuente.contexto for fuente in FUENTES)


def test_saneador_qlik_descarta_navegacion_y_pie() -> None:
    source = "<nav>menú</nav><main><h1>Título</h1><p>Contenido</p></main>"

    result = _texto_principal(source)

    assert "menú" not in result
    assert "Título" in result
    assert "Contenido" in result


def test_indice_qlik_es_reproducible(tmp_path: Path) -> None:
    escribir_indice(FUENTES[:2], tmp_path)

    result = (tmp_path / "INDEX.md").read_text(encoding="utf-8")

    assert "| `script-syntax` |" in result
    assert "| `load` |" in result
