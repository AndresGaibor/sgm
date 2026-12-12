"""Referencias a macrovariables dentro de un texto: `&x` -> `$(x)` (`dollar-sign-expansion.md`)."""

from __future__ import annotations

import re

_REF = re.compile(r"&([A-Za-z_]\w*)\.?")


def plantilla_texto(texto: str) -> str:
    """Sustituye cada `&nombre` o `&nombre.` por `$(nombre)`."""
    return _REF.sub(lambda m: f"$({m.group(1)})", texto)
