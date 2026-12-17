"""Formatos SAS de usuario discretos y declarados."""

from __future__ import annotations

import re

from sgm.ir.formatos_usuario import FormatoUsuario
from sgm.qlik.dataflow.expressions import _qlik_text_literal


def expand_user_formats(text: str, formats: list[FormatoUsuario]) -> str:
    """Expande PUT de campo simple con valores discretos ASCII seguros."""
    lookup = {f.nombre.casefold(): f for f in formats}

    def replace(match: re.Match) -> str:
        field, name = match.groups()
        fmt = lookup.get(name.casefold())
        if not fmt or not fmt.rangos or len(fmt.rangos) > 20:
            return match[0]
        values = [v for pair in fmt.rangos for v in pair]
        if fmt.otro is not None:
            values.append(fmt.otro)
        if not all(isinstance(v, str) and _qlik_text_literal(repr(v)) for v in values):
            return match[0]
        result = _qlik_text_literal(repr(fmt.otro)) if fmt.otro is not None else f"[{field}]"
        for key, value in reversed(fmt.rangos):
            result = (
                f"If(RTrim([{field}]) = {_qlik_text_literal(repr(key))}, "
                f"{_qlik_text_literal(repr(value))}, {result})"
            )
        return result

    # Se conserva la IR original cuando la forma no se puede expresar.
    return re.sub(
        r"(?i)PUT\s*\(\s*([A-Za-z_]\w*)\s*,\s*(\$[A-Za-z_]\w*)\.\s*\)",
        replace, text,
    )
