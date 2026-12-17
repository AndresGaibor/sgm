"""Destino `qlik-dataflow` de `sgm migrar`: un `.dfw` por componente traducible, con informe."""

from __future__ import annotations

from pathlib import Path

import typer

from sgm.ingest.lote import Entry, summarize, translate_all, write_report


def migrar_dataflow(
    entradas: list[Entry], out: Path, workers: int, omitidas: int,
    externos: dict[str, str] | None = None,
) -> None:
    """Escribe los `.dfw`, `informe.json` y `resumen.md`; termina en 0 aunque un CPF no se lea.

    Los `.dfw` son estructurales y locales (no importables). Lo que no se traduce queda en el
    informe con su motivo.
    """
    resultados = translate_all(entradas, out, workers, externos)
    informe = write_report(resultados, out)
    resumen = summarize(resultados)
    typer.echo(
        f"{resumen['proyectos']} proyectos: {resumen['estados']}; "
        f"{resumen['componentes_con_dfw']}/{resumen['componentes_con_datos']} "
        "componentes con datos tienen .dfw"
    )
    if omitidas:
        typer.echo(f"{omitidas} versión(es) anterior(es) omitida(s); use --familias todas.")
    typer.echo(f"Informe: {informe}")
