"""Comandos `sgm case` y `sgm rules`: casos de prueba, reglas nuevas y su validación."""

from pathlib import Path
from typing import Annotated

import typer

from sgm import generadores
from sgm import rules_validate as rules_validate_mod

rules_app = typer.Typer(help="Reglas, casos y configuración.", no_args_is_help=True)


case_app = typer.Typer(help="Casos de prueba declarativos.", no_args_is_help=True)


@case_app.command("new")
def case_new(
    from_gap: Annotated[str, typer.Option("--from-gap", help="Firma del hueco.")],
    fuente: Annotated[
        Path, typer.Option("--fuente", help="Programa o carpeta donde está el hueco.")
    ],
) -> None:
    """Crea tests/cases/<firma>/ con el fragmento anonimizado del hueco y su estado actual."""
    try:
        carpeta = generadores.crear_caso(from_gap, fuente)
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(f"Caso creado: {carpeta}")


@rules_app.command("new")
def rules_new(
    tipo: Annotated[str, typer.Argument(help="proc, statement, function, intrinsic o mapping.")],
    from_gap: Annotated[str, typer.Option("--from-gap", help="Firma del hueco.")],
    fuente: Annotated[
        Path | None,
        typer.Option("--fuente", help="Programa o carpeta; hace falta si el caso no existe."),
    ] = None,
) -> None:
    """Crea el archivo de reglas prellenado (status parcial) y apunta a su caso."""
    try:
        destino = generadores.crear_regla(tipo, from_gap, fuente)
    except (ValueError, FileExistsError, FileNotFoundError) as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(f"Regla creada: {destino}. Complétala y corre `sgm rules validate`.")


@rules_app.command("validate")
def rules_validate() -> None:
    """Valida reglas, casos y configuración contra sus esquemas. Sale con 1 si hay errores."""
    problems = rules_validate_mod.validate()
    for problem in problems:
        typer.echo(str(problem))
    if problems:
        typer.echo(f"{len(problems)} problemas.")
        raise typer.Exit(code=1)
    typer.echo("Reglas, casos y configuración válidos.")
