"""Comando `sgm qlik`: traduce proyectos CPF y programas SAS a `.dfw` locales con informe."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from sgm.qlik_dataflow_batch import discover, summarize, translate_all, write_report


def qlik_command(
    sources: Annotated[
        list[Path], typer.Argument(help="Archivos .cpf/.sas, carpetas o .zip con proyectos.")
    ],
    out: Annotated[Path, typer.Option("--out", help="Carpeta de salida.")] = Path("out/qlik"),
    workers: Annotated[int, typer.Option("--workers", min=1, help="Procesos en paralelo.")] = 1,
    limit: Annotated[int, typer.Option("--limit", min=0, help="Solo N; 0 = todos")] = 0,
) -> None:
    """Escribe un `.dfw` por componente traducible, `informe.json` y `resumen.md`.

    Los `.dfw` son estructurales y locales (no importables). Lo que no se traduce queda en el
    informe con su motivo; el comando termina en 0 aunque un proyecto no se pueda leer.
    """
    missing = [str(source) for source in sources if not source.exists()]
    if missing:
        raise typer.BadParameter(f"no existe: {', '.join(missing)}")
    entries = discover(sources)
    if limit:
        entries = entries[:limit]
    if not entries:
        typer.echo("No hay proyectos .cpf ni .sas en las entradas.")
        raise typer.Exit(code=1)
    results = translate_all(entries, out, workers)
    report = write_report(results, out)
    summary = summarize(results)
    typer.echo(
        f"{summary['proyectos']} proyectos: {summary['estados']}; "
        f"{summary['componentes_con_dfw']}/{summary['componentes_con_datos']} "
        "componentes con datos tienen .dfw"
    )
    typer.echo(f"Informe: {report}")
