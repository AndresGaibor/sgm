"""Construcción de sentencias LOAD de Qlik (`load-statement.md`, `resident.md`, `join.md`)."""

from __future__ import annotations


def cargar_residente(
    destino: str | None,
    origen: str,
    campos: str = "*",
    *,
    donde: str | None = None,
    agrupar: list[str] | None = None,
    ordenar: list[str] | None = None,
    distinto: bool = False,
    unir: tuple[str, str] | None = None,
) -> str:
    """`[destino]: NoConcatenate LOAD … RESIDENT [origen] …;`; con `unir=("LEFT JOIN", tabla)`,
    el JOIN de ese tipo sobre `[tabla]`.

    `NoConcatenate` evita la autoconcatenación de tablas con los mismos campos
    (`concatenate-tables.md`). Las cláusulas van en el orden que exige Qlik.
    """
    partes = []
    if unir is not None:
        partes.append(f"{unir[0]} ([{unir[1]}])")
    elif destino is not None:
        partes.extend([f"[{destino}]:", "NoConcatenate"])
    partes.append(f"LOAD {'DISTINCT ' if distinto else ''}{campos}")
    partes.append(f"RESIDENT [{origen}]")
    if donde:
        partes.append(f"WHERE {donde}")
    if agrupar:
        partes.append("GROUP BY " + ", ".join(agrupar))
    if ordenar:
        partes.append("ORDER BY " + ", ".join(ordenar))
    return "\n".join(partes) + ";"


def lista_campos(campos: list[str]) -> str:
    return ", ".join(f"[{c}]" for c in campos)
