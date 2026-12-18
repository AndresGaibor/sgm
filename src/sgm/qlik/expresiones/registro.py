"""Funciones de Qlik que el traductor emite y la página que cada una cita.

`PAGINAS` va de nombre de función Qlik al `slug` de `docs/referencia/qlik/`. Una función que no
está aquí no se puede emitir: sin página no hay equivalencia. `tests/unit/test_qlik_expresiones.py`
comprueba que cada nombre aparece en su página.
"""

from __future__ import annotations

PAGINAS: dict[str, str] = {
    "Upper": "string-functions", "Lower": "string-functions", "Capitalize": "string-functions",
    "Trim": "string-functions", "RTrim": "string-functions", "LTrim": "string-functions",
    "Len": "string-functions", "Mid": "string-functions", "Index": "string-functions",
    "Replace": "string-functions", "PurgeChar": "string-functions",
    "SubField": "string-functions", "Repeat": "string-functions",
    "Fabs": "general-numeric-functions", "Ceil": "general-numeric-functions",
    "Floor": "general-numeric-functions", "Round": "general-numeric-functions",
    "Mod": "general-numeric-functions", "Sign": "general-numeric-functions",
    "Sqrt": "sqrt", "Log": "log", "Log10": "log10", "Exp": "exp",
    "RangeMin": "range-functions", "RangeMax": "range-functions",
    "RangeSum": "range-functions", "RangeAvg": "range-functions",
    "Today": "today", "Year": "year", "Month": "month", "Day": "day",
    "MakeDate": "makedate", "AddMonths": "addmonths",
    "MonthStart": "monthstart", "MonthEnd": "monthend",
    "Quarter": "date-time-functions", "Frac": "general-numeric-functions",
    "RangeNumericCount": "range-functions", "RangeMissingCount": "range-functions",
    "Now": "now", "Hour": "hour", "Minute": "minute", "Second": "second", "Rand": "rand",
    "SubStringCount": "substringcount", "Chr": "chr",
    "Coalesce": "coalesce", "Null": "null-functions", "If": "conditional-functions",
    "Match": "match",
    "WildMatch": "wildmatch", "IsNull": "null-functions",
    "Num": "formatting-functions", "Date": "formatting-functions", "Text": "formatting-functions",
    "Num#": "interpretation-functions", "Date#": "date-hash",
    "RowNo": "rowno", "ApplyMap": "applymap", "Peek": "peek", "Previous": "previous",
    # Agregados de LOAD … GROUP BY, tablas y listas: los emite el script, no las expresiones.
    "Sum": "sum", "Count": "counter-aggregation-functions",
    "Avg": "statistical-aggregation-functions",
    "Stdev": "statistical-aggregation-functions", "Min": "basic-aggregation-functions",
    "Max": "basic-aggregation-functions", "Concat": "concat",
    "NoOfRows": "noofrows", "NoOfTables": "table-functions", "TableName": "table-functions",
}

# Funciones que solo existen en el script de carga (catálogo `rules/qlik/catalogo/funciones.yaml`,
# `contexto: [script]`): en un campo calculado de DataFlow no se pueden usar.
SOLO_SCRIPT = frozenset({
    "RangeMin", "RangeMax", "RangeSum", "RangeAvg", "MonthStart", "MonthEnd",
    "Quarter", "RangeNumericCount", "RangeMissingCount",
})
