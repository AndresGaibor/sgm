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
)


def por_slug(slug: str) -> QlikFuente:
    """Devuelve una fuente o falla con un mensaje útil para el catálogo."""
    for fuente in FUENTES:
        if fuente.slug == slug:
            return fuente
    raise KeyError(f"fuente Qlik desconocida: {slug}")
