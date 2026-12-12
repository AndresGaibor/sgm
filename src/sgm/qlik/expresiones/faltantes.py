"""Valores faltantes de SAS en expresiones Qlik (regla única).

SAS (lrcon, «Missing Values»): el faltante numérico (`.`) es menor que cualquier número, el
carácter faltante es un blanco y no hay diferencia entre blanco y faltante. Qlik
(`null-value-handling.md`, `null-functions.md`): NULL no es igual ni distinto de nada y una
comparación con NULL no es verdadera.

- Numérico: `missing(x)` / `x = .`  -> `IsNull(x)`.
- Carácter: `x = ''` / `missing(x)` -> `Len(Trim(x)) = 0` (cubre NULL y blancos).
- Sin tipo conocido: ambas, unidas con `or`.
- Orden: `x < k`, `x <= k` y `x <> k` son verdaderos en SAS cuando `x` falta; en Qlik no. Se
  les antepone el test de faltante, salvo que la columna figure como no nula.
  `x > k`, `x >= k` y `x = k` coinciden y no cambian.
"""

from __future__ import annotations

NUMERICO = "num"
CARACTER = "char"
_NECESITAN_FALTANTE = {"<", "<=", "<>"}


def es_faltante(texto: str, tipo: str | None) -> str:
    """Test de faltante sobre una expresión Qlik ya renderizada."""
    if tipo == NUMERICO:
        return f"IsNull({texto})"
    if tipo == CARACTER:
        return f"Len(Trim({texto})) = 0"
    return f"(IsNull({texto}) or Len(Trim({texto})) = 0)"


def comparacion(op: str, izq: str, der: str, tipo_izq: str | None, nula_izq: bool) -> str:
    """Comparación `izq op der` con la semántica SAS cuando `izq` puede faltar."""
    base = f"{izq} {op} {der}"
    if op in _NECESITAN_FALTANTE and nula_izq:
        return f"({es_faltante(izq, tipo_izq)} or {base})"
    return f"({base})"
