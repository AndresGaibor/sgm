"""Resolución local de LIBNAME con esquema físico explícito."""

import re

from sgm.frontend.libnames import info_libname
from sgm.frontend.program import ProgramAnalysis
from sgm.frontend.steps_tipos import Libname

_OPTION = re.compile(r"(?i)\s*([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*|'[A-Za-z_]\w*'|\"[A-Za-z_]\w*\")")


def explicit_libnames(analysis: ProgramAnalysis, program: str) -> dict[str, dict[str, str]]:
    """Solo infiere motores y esquemas declarados de forma inequívoca en el programa."""
    decisions: dict[str, dict[str, str]] = {}
    ambiguous: set[str] = set()
    for item in analysis.items:
        if item.file != program or not isinstance(item.item, Libname):
            continue
        info = info_libname(item.item)
        if info.opciones == "clear":
            continue
        name = info.nombre
        if info.motor not in {"impala", "postgres"}:
            ambiguous.add(name)
            continue
        options = {}
        pos = 0
        while pos < len(info.opciones):
            match = _OPTION.match(info.opciones, pos)
            if not match:
                break
            key, value = match.groups()
            key = key.casefold()
            if key in options:
                break
            options[key] = value.strip("'\"")
            pos = match.end()
        if pos != len(info.opciones) or "schema" not in options:
            ambiguous.add(name)
            continue
        decision = {"motor": info.motor, "base": options["schema"]}
        if name in decisions and decisions[name] != decision:
            ambiguous.add(name)
        decisions[name] = decision
    return {name: value for name, value in decisions.items() if name not in ambiguous}
