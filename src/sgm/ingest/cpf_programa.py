"""Programa SAS que sale de un CPF: sus bloques de código, en orden de dependencia."""

from __future__ import annotations

from sgm.ingest.cpf import parse_cpf_json


def program_from_cpf(text: str) -> tuple[str, list[tuple[int, str]], str]:
    """Une los bloques de código de un CPF en un programa, en orden de dependencia.

    Devuelve el programa, el inicio de cada bloque (línea 1-based, etiqueta) y el origen:
    `cpf`, o `sas` si el archivo es SAS suelto con extensión `.cpf`. Un JSON malformado o un CPF
    que el lector rechaza lanza `ValueError` con el motivo.
    """
    if not text.lstrip().startswith("{"):
        return text, [(1, "archivo")], "sas"
    project = parse_cpf_json(text)
    parts: list[str] = []
    starts: list[tuple[int, str]] = []
    line = 1
    for block in project.code_blocks():
        source = (block.source or "").rstrip("\n")
        if not source.strip():
            continue
        etiqueta = "/".join([*block.labels, block.etiqueta]) if block.etiqueta else ""
        starts.append((line, etiqueta or "/".join(block.path[1:]) or block.path[0]))
        parts.append(source)
        line += source.count("\n") + 2
    return "\n\n".join(parts) + "\n", starts, "cpf"
