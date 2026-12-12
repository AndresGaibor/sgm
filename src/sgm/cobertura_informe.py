"""Escritura del informe de cobertura en Markdown. Sin fechas: misma entrada, mismos bytes (C5)."""

from __future__ import annotations

from sgm.cobertura import ESTADOS, Informe


def render(rep: Informe) -> str:
    lineas = [
        f"# Cobertura del destino `{rep.destino}`",
        "",
        "Generado por `sgm cobertura`. Cada construcción SAS del catálogo aparece con su página",
        "y su estado en este destino: `soportada`, `parcial` o `sin equivalente`. Lo que no tiene",
        "tratamiento declarado en `rules/cobertura/` cuenta como `sin equivalente`.",
        "",
    ]
    if rep.nota:
        lineas += [f"> {rep.nota}", ""]
    lineas += ["## Resumen", "", "| Estado | Construcciones |", "| --- | ---: |"]
    lineas += [f"| {e} | {sum(1 for f in rep.filas if f.estado == e)} |" for e in ESTADOS]
    lineas += ["", "## Construcciones", ""]
    if rep.filas:
        lineas += [
            "| Catálogo | Id | Construcción | Página | Estado SAS | Estado en destino | Nota |"
            " Evidencia |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        lineas += [
            f"| {_celda(f.catalogo)} | {_celda(f.id)} | {_celda(f.nombre)} | {_celda(f.fuente)} "
            f"| {_celda(f.estado_sas)} | {f.estado} | {_celda(f.nota)} | {_celda(f.evidencia)} |"
            for f in rep.filas
        ]
    lineas += ["", "## Corpus: casos que no traducen completo", ""]
    if rep.pendientes:
        lineas += ["| Motivo | Casos |", "| --- | ---: |"]
        lineas += [f"| {_celda(m)} | {n} |" for m, n in rep.pendientes.items()]
    else:
        lineas.append("Sin medición de corpus para este destino.")
    return "\n".join(lineas) + "\n"


def _celda(texto: str) -> str:
    return texto.replace("|", "\\|").replace("\n", " ")
