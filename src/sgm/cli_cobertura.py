"""Comando `sgm cobertura`: escribe `docs/cobertura-<destino>.md` (criterio C1)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from sgm.cobertura import DESTINOS, informe
from sgm.cobertura_informe import render
from sgm.compile import ROOT_DIR


def cobertura_command(
    destino: Annotated[
        str, typer.Option("--destino", help=f"Uno de: {', '.join(DESTINOS)}.")
    ],
    salida: Annotated[
        Path, typer.Option("--salida", help="Carpeta donde escribir el informe.")
    ] = ROOT_DIR / "docs",
) -> None:
    """Escribe el informe de cobertura del destino indicado."""
    if destino not in DESTINOS:
        raise typer.BadParameter(f"destino desconocido: {destino!r}", param_hint="--destino")
    rep = informe(destino, ROOT_DIR)
    salida.mkdir(parents=True, exist_ok=True)
    ruta = salida / f"cobertura-{destino}.md"
    ruta.write_text(render(rep), encoding="utf-8", newline="\n")
    typer.echo(f"Cobertura {destino}: {len(rep.filas)} construcciones -> {ruta}")
