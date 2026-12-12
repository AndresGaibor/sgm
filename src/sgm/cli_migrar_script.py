"""Destino `qlik-script` de `sgm migrar`: un `.qvs` por programa, con informes y entornos."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import typer

from sgm.cli_migrar_entradas import _nombre_seguro
from sgm.ingest.cpf_programa import program_from_cpf
from sgm.ingest.lote import Entry
from sgm.qlik.script.migrar import migrar_script


def migrar_qlik_script(
    entradas: list[Entry], out: Path, externos: dict[str, str] | None, omitidas: int
) -> None:
    """Escribe `<out>/<programa>/qlik-script/`; un proyecto ilegible se informa y se sigue."""
    total, ilegibles, estados = 0, 0, Counter()
    codigos: Counter[str] = Counter()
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
        resultado = migrar_script(texto, nombre, out, externos, bloques)
        total += 1
        if resultado.error:
            ilegibles += 1
            typer.echo(f"{entrada.name}: {resultado.error}")
            continue
        estados.update(resultado.estados)
        codigos.update(codigo for codigo, _ in resultado.pendientes)
        if resultado.hallazgos_seguridad or resultado.fallo_seguridad:
            bloqueados.append(resultado)
    typer.echo(
        f"{total} programa(s) a Qlik Script: "
        + ", ".join(f"{e} {estados.get(e, 0)}"
                    for e in ("soportado", "parcial", "reemplazado", "pendiente"))
        + f". Salida en {out}."
    )
    if codigos:
        typer.echo("Pendientes más frecuentes: "
                   + ", ".join(f"{c} ({n})" for c, n in codigos.most_common(5)))
    if ilegibles:
        typer.echo(f"{ilegibles} proyecto(s) ilegible(s).")
    if omitidas:
        typer.echo(f"{omitidas} versión(es) anterior(es) omitida(s); use --familias todas.")
    if bloqueados:
        typer.echo(f"Compuerta de seguridad: {len(bloqueados)} paquete(s) no publicado(s).")
        raise typer.Exit(code=1)
