"""Comandos `sgm gaps`: inventario de huecos guardado."""

from typing import Annotated

import typer

from sgm.store import gaps as gap_store
from sgm.store.db import Store

gaps_app = typer.Typer(help="Inventario de huecos.", no_args_is_help=True)


@gaps_app.command("list")
def gaps_list(
    top: Annotated[int, typer.Option("--top", help="Cuántos huecos mostrar.")] = 20,
    owner: Annotated[str | None, typer.Option("--owner", help="Solo los de este dueño.")] = None,
    file: Annotated[
        str | None,
        typer.Option("--file", help="Solo los que aparecen en un archivo con este texto."),
    ] = None,
) -> None:
    """Huecos ordenados por archivos y ocurrencias, con dueño, arreglo y comando sugerido."""
    with Store() as store:
        rows = gap_store.top(store, top, owner=owner, file=file)
    if not rows:
        if owner or file:
            typer.echo("No hay huecos con esos filtros.")
        else:
            typer.echo("No hay huecos guardados. Compila primero con `sgm compile`.")
        return
    for row in rows:
        example = row["example"] or {}
        typer.echo(
            f"{row['signature']}  {row['reason']}  dueño={row['owner']}  "
            f"archivos={len(row['files'])}  ocurrencias={row['occurrences']}"
        )
        if example:
            typer.echo(
                f"  ejemplo: {example['file']}:{example['line_start']}-{example['line_end']}"
                f"  {example['texto']}"
            )
        typer.echo(f"  se cierra con: {row['fix_with'] or 'sin arreglo registrado'}")
        typer.echo(f"  comando: {row['comando']}")
