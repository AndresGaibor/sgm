"""Destino `qlik-mixto` de `sgm migrar`: script partido en tramos de DataFlow, uno por programa."""

from __future__ import annotations

from pathlib import Path

import typer

from sgm.cli_migrar_entradas import _nombre_seguro
from sgm.ingest.cpf_programa import program_from_cpf
from sgm.ingest.lote import Entry
from sgm.qlik.mixto import migrar_mixto


def migrar_qlik_mixto(
    entradas: list[Entry], out: Path, externos: dict[str, str] | None, omitidas: int
) -> None:
    """Escribe `<out>/<programa>/qlik-mixto/`; un proyecto ilegible se informa y se sigue."""
    total, ilegibles, partes, tramos = 0, 0, 0, 0
    bloqueados = []
    for entrada in entradas:
        try:
            texto, inicios, _ = program_from_cpf(entrada.read())
        except ValueError as error:
            ilegibles += 1
            typer.echo(f"{entrada.name}: no se pudo leer ({error})")
            continue
        nombre = _nombre_seguro(Path(entrada.name).with_suffix("").as_posix())
        bloques = inicios if len(inicios) > 1 else None
        resultado = migrar_mixto(texto, nombre, out, externos=externos, bloques=bloques)
        total += 1
        if resultado.error:
            ilegibles += 1
            typer.echo(f"{entrada.name}: {resultado.error}")
            continue
        partes += resultado.partes
        tramos += resultado.dataflow
        if resultado.fallo_seguridad:
            bloqueados.append(resultado)
    typer.echo(
        f"{total} programa(s) a Qlik mixto: {partes} parte(s) de script, "
        f"{tramos} tramo(s) de DataFlow. Salida en {out}."
    )
    if ilegibles:
        typer.echo(f"{ilegibles} proyecto(s) ilegible(s).")
    if omitidas:
        typer.echo(f"{omitidas} versión(es) anterior(es) omitida(s); use --familias todas.")
    if bloqueados:
        typer.echo(f"Compuerta de seguridad: {len(bloqueados)} paquete(s) no publicado(s).")
        raise typer.Exit(code=1)
