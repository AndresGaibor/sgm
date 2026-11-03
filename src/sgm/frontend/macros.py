"""Expansor de macros con evaluación parcial.

Trabaja sobre las sentencias crudas del lexer (no sobre pasos), porque `%if`, `%do` y `%let` cortan el
código de forma que solo se entiende con la secuencia completa. Resuelve lo constante: `%let` con valor
fijo, `&var` conocidas, `%if` y `%do` con condición o límites constantes, y llamadas a macros definidas.
Lo que depende de la ejecución (`call symput`, `%sysfunc` sobre datos, `into :var` en SQL, condiciones
o límites no constantes) se marca como `MacroDynamic` con motivo `MACRO_DINAMICA`.

Nunca se adivina: un valor desconocido queda como desconocido y el texto original se conserva.
"""


from sgm.frontend.macro_expander import Expander
from sgm.frontend.macro_model import (
    MAX_DEPTH,
    MAX_ITERATIONS,
    REASON,
    Expanded,
    MacroDynamic,
    MacroEntry,
    MacroIndex,
    index_file,
    split_top,
)

__all__ = [
    "MAX_DEPTH",
    "MAX_ITERATIONS",
    "REASON",
    "Expanded",
    "Expander",
    "MacroDynamic",
    "MacroEntry",
    "MacroIndex",
    "index_file",
    "split_top",
]
