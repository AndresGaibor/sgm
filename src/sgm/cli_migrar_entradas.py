"""Entradas de `sgm migrar`: `.sas`, `.cpf`, `.zip` y carpetas, con familias de versiones."""

from __future__ import annotations

import re
from pathlib import Path

from sgm.ingest.cpf_programa import program_from_cpf
from sgm.ingest.familias import agrupar
from sgm.ingest.lote import Entry, discover

DESTINOS = ("talend", "qlik-script", "qlik-dataflow", "qlik-mixto")
FAMILIAS = ("ultimas", "todas")
_NO_SAS = {".cpf", ".zip"}


def necesita_ingesta(fuentes: list[Path]) -> bool:
    """True si alguna entrada es `.cpf`/`.zip`, varias entradas o una carpeta con `.cpf`/`.zip`."""
    if len(fuentes) != 1:
        return True
    fuente = fuentes[0]
    if fuente.is_dir():
        return any(p.suffix.casefold() in _NO_SAS for p in fuente.rglob("*") if p.is_file())
    return fuente.suffix.casefold() in _NO_SAS


def entradas(fuentes: list[Path], familias: str) -> tuple[list[Entry], int]:
    """Proyectos de las entradas en orden estable y cuántas versiones anteriores se omitieron."""
    todas = discover(fuentes)
    if familias == "todas":
        return todas, 0
    elegidas = [familia.ultima for familia in agrupar(todas)]
    return elegidas, len(todas) - len(elegidas)


def _nombre_seguro(nombre: str) -> str:
    return re.sub(r"[^\w.-]+", "_", nombre).strip("_") or "programa"


def preparar_programa(entrada: Entry, carpeta: Path) -> tuple[Path, str]:
    """Escribe el SAS de una entrada en `carpeta` y devuelve su ruta y el origen (`cpf`/`sas`).

    Un CPF ilegible lanza `ValueError` con el motivo; quien llama lo informa y sigue.
    """
    programa, _, origen = program_from_cpf(entrada.read())
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{_nombre_seguro(Path(entrada.name).with_suffix('').as_posix())}.sas"
    ruta.write_text(programa, encoding="utf-8", newline="\n")
    return ruta, origen
