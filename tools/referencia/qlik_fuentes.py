"""Fuentes oficiales de Qlik Cloud para el catálogo del migrador."""

from __future__ import annotations

from dataclasses import dataclass

BASE = "https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/"


@dataclass(frozen=True)
class QlikFuente:
    slug: str
    titulo: str
    ruta: str
    contexto: tuple[str, ...]

    @property
    def url(self) -> str:
        return BASE + self.ruta


FUENTES: tuple[QlikFuente, ...] = (
    QlikFuente(
        "script-syntax", "Script syntax overview", "Scripting/script-syntax.htm", ("script",)
    ),
    QlikFuente("load", "Load", "Script/load.htm", ("script",)),
    QlikFuente("select", "Select", "Script/Select.htm", ("script",)),
    QlikFuente("sql", "SQL", "Script/SQL.htm", ("script",)),
    QlikFuente("store", "Store", "Script/Store.htm", ("script",)),
    QlikFuente("drop", "Drop", "Script/drop.htm", ("script",)),
    QlikFuente("rename", "Rename", "Script/rename.htm", ("script",)),
    QlikFuente("qualify", "Qualify", "Script/qualify.htm", ("script",)),
    QlikFuente("set", "Set", "Script/Set.htm", ("script",)),
    QlikFuente("let", "Let", "script/Let.htm", ("script",)),
    QlikFuente(
        "subroutine", "Subroutines", "ScriptControlStatements/subroutines.htm", ("script",)
    ),
    QlikFuente("call", "Call", "ScriptControlStatements/Call.htm", ("script",)),
    QlikFuente("for", "For", "ScriptControlStatements/For.htm", ("script",)),
    QlikFuente("do", "Do", "ScriptControlStatements/Do.htm", ("script",)),
    QlikFuente("if", "If", "ScriptControlStatements/If.htm", ("script",)),
    QlikFuente("exit", "Exit", "ScriptControlStatements/Exit.htm", ("script",)),
    QlikFuente("trace", "Trace", "ScriptControlStatements/Trace.htm", ("script",)),
    QlikFuente("connect", "Connect", "Script/Connect.htm", ("script",)),
    QlikFuente("null-as-value", "NullAsValue", "Script/NullAsValue.htm", ("script",)),
    QlikFuente("join", "Join", "ScriptPrefixes/Join.htm", ("script", "dataflow")),
    QlikFuente("keep", "Keep", "ScriptPrefixes/Keep.htm", ("script", "dataflow")),
    QlikFuente(
        "concatenate", "Concatenate", "ScriptPrefixes/concatenate.htm", ("script", "dataflow")
    ),
    QlikFuente("mapping", "Mapping", "ScriptPrefixes/Mapping.htm", ("script", "dataflow")),
    QlikFuente(
        "applymap", "ApplyMap", "ScriptingFunctions/ApplyMap.htm", ("script", "dataflow")
    ),
    QlikFuente("peek", "Peek", "ScriptingFunctions/Peek.htm", ("script", "dataflow")),
    QlikFuente("previous", "Previous", "ScriptingFunctions/Previous.htm", ("script", "dataflow")),
    QlikFuente("rowno", "RowNo", "ScriptingFunctions/RowNo.htm", ("script", "dataflow")),
    QlikFuente(
        "autonumber", "AutoNumber", "ScriptingFunctions/AutoNumber.htm", ("script", "dataflow")
    ),
    QlikFuente("exists", "Exists", "ScriptingFunctions/Exists.htm", ("script", "dataflow")),
    QlikFuente(
        "date-hash",
        "Date#",
        "ScriptingInterpretationFunctions/DateHash.htm",
        ("script", "dataflow"),
    ),
    QlikFuente(
        "makedate", "MakeDate", "ScriptingDateAndTimeFunctions/MakeDate.htm", ("script", "dataflow")
    ),
    QlikFuente(
        "addmonths",
        "AddMonths",
        "ScriptingDateAndTimeFunctions/AddMonths.htm",
        ("script", "dataflow"),
    ),
    QlikFuente(
        "dollar-sign-expansion",
        "Dollar-sign expansions",
        "Scripting/dollar-sign-expansion.htm",
        ("script",),
    ),
    QlikFuente("include", "Include", "ScriptControlStatements/Include.htm", ("script",)),
    QlikFuente(
        "resident",
        "Loading from a previously loaded table",
        "LoadData/load-data-from-previously-loaded-table.htm",
        ("script",),
    ),
    QlikFuente("qvd", "Working with QVD files", "LoadData/work-with-QVD-files.htm", ("script",)),
    QlikFuente(
        "dataflow-processors",
        "Data flow processors",
        "DataFlow/data-flow-processors.htm",
        ("dataflow",),
    ),
    QlikFuente(
        "dataflow-limitations",
        "Data flow limitations",
        "DataFlow/Known-limitations-data-flow.htm",
        ("dataflow",),
    ),
    QlikFuente(
        "string-functions",
        "String functions",
        "Scripting/StringFunctions/string-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "mathematical-functions",
        "Mathematical functions",
        "Scripting/MathematicalFunctions/mathematical-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "general-numeric-functions",
        "General numeric functions",
        "ChartFunctions/GeneralNumericFunctions/general-numeric-functions-charts.htm",
        ("script",),
    ),
    QlikFuente(
        "date-time-functions",
        "Date and time functions",
        "Scripting/DateAndTimeFunctions/date-time-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "interpretation-functions",
        "Interpretation functions",
        "Scripting/InterpretationFunctions/interpretation-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "formatting-functions",
        "Formatting functions",
        "Scripting/FormattingFunctions/formatting-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "conditional-functions",
        "Conditional functions",
        "Scripting/ConditionalFunctions/conditional-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "null-functions",
        "NULL functions",
        "Scripting/NullFunctions/null-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "mapping-functions",
        "Mapping functions",
        "Scripting/MappingFunctions/mapping-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "inter-record-functions",
        "Inter-record functions",
        "ChartFunctions/InterRecordFunctions/inter-record-functions-charts.htm",
        ("script",),
    ),
    QlikFuente(
        "range-functions",
        "Range functions",
        "ChartFunctions/RangeFunctions/RangeFunctionsInCharts.htm",
        ("script",),
    ),
    QlikFuente(
        "concatenate-tables",
        "Concatenating tables",
        "LoadData/concatenate-tables.htm",
        ("script",),
    ),
    QlikFuente(
        "null-value-handling",
        "Null value handling",
        "Scripting/null-value-handling.htm",
        ("script",),
    ),
    QlikFuente(
        "today",
        "Today",
        "Scripting/DateAndTimeFunctions/today.htm",
        ("script",),
    ),
    QlikFuente(
        "monthstart",
        "MonthStart",
        "Scripting/DateAndTimeFunctions/monthstart.htm",
        ("script",),
    ),
    QlikFuente(
        "monthend",
        "MonthEnd",
        "Scripting/DateAndTimeFunctions/monthend.htm",
        ("script",),
    ),
    QlikFuente(
        "year",
        "Year",
        "Scripting/DateAndTimeFunctions/year.htm",
        ("script",),
    ),
    QlikFuente(
        "month",
        "Month",
        "Scripting/DateAndTimeFunctions/month.htm",
        ("script",),
    ),
    QlikFuente(
        "day",
        "Day",
        "Scripting/DateAndTimeFunctions/day.htm",
        ("script",),
    ),
    QlikFuente(
        "match",
        "Match",
        "Scripting/ConditionalFunctions/match.htm",
        ("script",),
    ),
    QlikFuente(
        "wildmatch",
        "WildMatch",
        "Scripting/ConditionalFunctions/wildmatch.htm",
        ("script",),
    ),
    QlikFuente(
        "alt",
        "Alt",
        "Scripting/ConditionalFunctions/alt.htm",
        ("script",),
    ),
    QlikFuente(
        "pick",
        "Pick",
        "Scripting/ConditionalFunctions/pick.htm",
        ("script",),
    ),
    QlikFuente(
        "coalesce",
        "Coalesce",
        "Scripting/NullFunctions/coalesce.htm",
        ("script",),
    ),
    QlikFuente(
        "sqrt",
        "Sqrt",
        "Scripting/MathematicalFunctions/sqrt.htm",
        ("script",),
    ),
    QlikFuente(
        "log",
        "Log",
        "Scripting/MathematicalFunctions/log.htm",
        ("script",),
    ),
    QlikFuente(
        "log10",
        "Log10",
        "Scripting/MathematicalFunctions/log10.htm",
        ("script",),
    ),
    QlikFuente(
        "exp",
        "Exp",
        "Scripting/MathematicalFunctions/exp.htm",
        ("script",),
    ),
    QlikFuente(
        "load-statement",
        "Load (regular statement)",
        "Scripting/ScriptRegularStatements/Load.htm",
        ("script",),
    ),
    QlikFuente(
        "aggregation-functions",
        "Aggregation functions",
        "Scripting/AggregationFunctions/aggregation-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "basic-aggregation-functions",
        "Basic aggregation functions",
        "Scripting/AggregationFunctions/basic-aggregation-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "counter-aggregation-functions",
        "Counter aggregation functions",
        "Scripting/CounterAggregationFunctions/counter-aggregation-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "statistical-aggregation-functions",
        "Statistical aggregation functions",
        "Scripting/StatisticalAggregationFunctions/statistical-aggregation-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "sum",
        "Sum",
        "Scripting/AggregationFunctions/sum.htm",
        ("script",),
    ),
    QlikFuente(
        "generic",
        "Generic",
        "Scripting/ScriptPrefixes/Generic.htm",
        ("script",),
    ),
    QlikFuente(
        "crosstable",
        "Crosstable",
        "Scripting/ScriptPrefixes/crosstable.htm",
        ("script",),
    ),
    QlikFuente(
        "table-functions",
        "Table functions",
        "Scripting/TableFunctions/table-functions.htm",
        ("script",),
    ),
    QlikFuente(
        "noofrows",
        "NoOfRows",
        "Scripting/TableFunctions/noofrows.htm",
        ("script",),
    ),
    QlikFuente(
        "concat",
        "Concat",
        "Scripting/StringAggregationFunctions/concat.htm",
        ("script",),
    ),
    QlikFuente(
        "rangesum",
        "RangeSum",
        "Scripting/RangeFunctions/rangesum.htm",
        ("script",),
    ),
    QlikFuente(
        "now",
        "Now",
        "Scripting/DateAndTimeFunctions/now.htm",
        ("script",),
    ),
    QlikFuente(
        "hour",
        "Hour",
        "Scripting/DateAndTimeFunctions/hour.htm",
        ("script",),
    ),
    QlikFuente(
        "minute",
        "Minute",
        "Scripting/DateAndTimeFunctions/minute.htm",
        ("script",),
    ),
    QlikFuente(
        "second",
        "Second",
        "Scripting/DateAndTimeFunctions/second.htm",
        ("script",),
    ),
    QlikFuente(
        "rand",
        "Rand",
        "Scripting/MathematicalFunctions/rand.htm",
        ("script",),
    ),
    QlikFuente(
        "substringcount",
        "SubStringCount",
        "Scripting/StringFunctions/substringcount.htm",
        ("script",),
    ),
    QlikFuente(
        "chr",
        "Chr",
        "Scripting/StringFunctions/chr.htm",
        ("script",),
    ),
)


def por_slug(slug: str) -> QlikFuente:
    """Devuelve una fuente o falla con un mensaje útil para el catálogo."""
    for fuente in FUENTES:
        if fuente.slug == slug:
            return fuente
    raise KeyError(f"fuente Qlik desconocida: {slug}")
