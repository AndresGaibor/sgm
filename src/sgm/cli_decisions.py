"""Comandos `sgm decisions`: decisiones pendientes, guardadas y registro de una nueva."""

from pathlib import Path
from typing import Annotated

import typer

from sgm import decisions as decisions_mod
from sgm.batch import compile_batch
from sgm.cli_support import _collect, _env
from sgm.store import overrides as override_store
from sgm.store.db import Store

decisions_app = typer.Typer(
    help="Decisiones del usuario por firma y alcance.", no_args_is_help=True
)


@decisions_app.command("pendientes")
def decisions_pending(
    source: Annotated[Path, typer.Argument(help="Archivo .sas o carpeta con programas.")],
    top: Annotated[int, typer.Option("--top", help="Cuántas firmas mostrar.")] = 30,
) -> None:
    """Decisiones pendientes agrupadas por firma: cuántos operadores y archivos la comparten."""
    files = _collect(source)
    if not files:
        typer.echo("No hay programas SAS en la fuente.")
        raise typer.Exit(code=1)
    compiled, _ = compile_batch(files, env=_env())
    totals = decisions_mod.totals(compiled)
    typer.echo(f"{totals['decisiones']} decisiones, {totals['firmas']} firmas únicas")
    for group in decisions_mod.group(compiled)[:top]:
        options = ", ".join(group.options)
        typer.echo(
            f"{group.signature}  operadores={group.operators}  archivos={len(group.files)}  "
            f"opciones=[{options}]  por_defecto={group.default}"
        )


@decisions_app.command("list")
def decisions_list() -> None:
    """Muestra las decisiones guardadas."""
    with Store() as store:
        items = override_store.list_overrides(store)
    if not items:
        typer.echo("No hay decisiones guardadas.")
        return
    for o in items:
        ref = f" ref={o.ref}" if o.ref else ""
        typer.echo(f"{o.signature}  {o.option}  alcance={o.scope}{ref}  motivo={o.reason}")


@decisions_app.command("set")
def decisions_set(
    signature: Annotated[str, typer.Argument(help="Firma del operador (la que muestra la guía).")],
    option: Annotated[str, typer.Argument(help="Opción elegida (un componente Talend).")],
    scope: Annotated[
        str, typer.Option("--scope", help="paso, archivo, proyecto o global.")
    ] = "global",
    ref: Annotated[
        str, typer.Option("--ref", help="Nombre del alcance (archivo:línea, archivo, proyecto).")
    ] = "",
    reason: Annotated[str, typer.Option("--reason", help="Motivo de la decisión.")] = "",
) -> None:
    """Guarda una decisión por firma y alcance."""
    try:
        with Store() as store:
            row = override_store.set_override(store, signature, option, scope, ref, reason)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(f"Guardada: {row.signature} -> {row.option} ({row.scope})")
