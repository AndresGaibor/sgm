"""Desenvuelve el SQL de Impala que viaja dentro de `EXECUTE (...) BY IMPALA` en PROC SQL.

Los proyectos reales escriben sus consultas como pass-through:
`execute (create table T stored as parquet as select ...) by impala;`. Para el traductor a Qlik
DataFlow, esa consulta es la misma que `create table T as select ...`: el SQL es idéntico y lo
ejecuta el motor, no SAS. Aquí solo se quita el envoltorio y la cláusula de almacenamiento, sin
tocar el SELECT. Las sentencias de mantenimiento de Impala (`drop`, `set`, `invalidate`,
`compute stats`, `refresh`) no mueven datos y se eliminan. Todo lo demás se deja intacto.

El texto resultante conserva el número de líneas: la evidencia del traductor sigue apuntando a
las mismas líneas del programa original.
"""

from __future__ import annotations

import re

_EXECUTE = re.compile(r"(?i)execute\b\s*(?:by\s+\w+\s*)?\(")
_TRAILER = re.compile(r"(?i)\s*(?:by\s+\w+\s*)?;")
_CREATE = re.compile(
    r"(?is)\A((?:\s*/\*.*?\*/)*\s*create\s+table)\s+(?:if\s+not\s+exists\s+)?"
    r"([\w.&]+)\s+stored\s+as\s+\w+\s+(as\b)"
)
_MAINTENANCE = re.compile(
    r"(?is)\A(?:\s*/\*.*?\*/)*\s*(?:drop\s+(?:table|view)|set\s|invalidate\s+metadata"
    r"|compute\s+(?:incremental\s+)?stats|refresh\s)"
)


def _newlines(text: str) -> str:
    return "\n" * text.count("\n")


def _skip_literal(text: str, index: int) -> int:
    """Índice posterior a la cadena o comentario que empieza en `index`, o `index` si no hay."""
    if text.startswith("/*", index):
        end = text.find("*/", index + 2)
        return len(text) if end < 0 else end + 2
    quote = text[index]
    if quote not in "'\"":
        return index
    position = index + 1
    while position < len(text):
        if text[position] == quote:
            if text[position + 1 : position + 2] == quote:
                position += 2
                continue
            return position + 1
        position += 1
    return len(text)


def _closing_paren(text: str, opening: int) -> int:
    depth = 0
    index = opening
    while index < len(text):
        skipped = _skip_literal(text, index) if text[index] in "'\"/" else index
        if skipped != index:
            index = skipped
            continue
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def _rewrite(inner: str) -> str | None:
    """SQL desenvuelto, `""` si la sentencia se elimina, `None` si no se reconoce."""
    if _MAINTENANCE.match(inner):
        return _newlines(inner)
    match = _CREATE.match(inner)
    if match is None:
        return None
    head = f"{match.group(1)} {match.group(2)} {match.group(3)}"
    return head + inner[match.end() :]


def unwrap_impala_execute(source: str) -> str:
    """Reescribe `execute (...) by impala;` con su SQL; conserva el número de líneas."""
    parts: list[str] = []
    index = 0
    copied = 0
    while index < len(source):
        char = source[index]
        if char in "'\"/":
            skipped = _skip_literal(source, index)
            index = skipped if skipped != index else index + 1
            continue
        match = _EXECUTE.match(source, index) if char in "eE" else None
        if match is None or (index and re.match(r"[\w%&.]", source[index - 1])):
            index += 1
            continue
        close = _closing_paren(source, match.end() - 1)
        trailer = _TRAILER.match(source, close + 1) if close >= 0 else None
        rewritten = _rewrite(source[match.end() : close]) if trailer else None
        if trailer is None or rewritten is None:
            index = match.end()
            continue
        parts.append(source[copied:index])
        parts.append(_newlines(source[index : match.end()]) + rewritten)
        parts.append(_newlines(source[close : trailer.end()]))
        if rewritten.strip():
            parts.append(";")
        copied = index = trailer.end()
    parts.append(source[copied:])
    return "".join(parts)
