"""Ordenación y salidas de duplicados acotadas."""

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.branches import BranchMap
from sgm.qlik.dataflow.models import DataFlowEdge, DataFlowNode


def all_distinct_sort(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Ordena por todas las columnas y elimina filas idénticas."""
    if len(inputs) != 1 or params.get("by") != ["_all_"]:
        return None
    if any(params.get("descending") or []) or params.get("noequals"):
        return None
    source, dest = f"LOCAL_ONLY_{inputs[0]}", f"LOCAL_ONLY_{node_id}"
    temp = "SGM_ALL_" + re.sub(r"[^A-Za-z0-9_]", "_", node_id)
    script = (
        f"LET vSgmKeys='';\nFOR vSgmI=1 TO NoOfFields('{source}')\n"
        f"LET vSgmKeys='$(vSgmKeys)' & If($(vSgmI)=1,'',',') & "
        f"'[' & FieldName($(vSgmI),'{source}') & ']';\nNEXT vSgmI\n"
        f"[{temp}]:\nNoConcatenate LOAD DISTINCT * Resident [{source}];\n"
        f"[{dest}]:\nNoConcatenate LOAD * Resident [{temp}] Order By $(vSgmKeys);\n"
        f"Drop Tables [{temp}], [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        ["Validar orden de columnas, colación y missing en Qlik."],
        list(evidence),
    )


def duplicate_routes(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Separa primera fila y duplicados de una clave ya ordenada."""
    keys, outputs, duplicates = (
        params.get("by"),
        params.get("outputs"),
        params.get("duplicate_outputs"),
    )
    if (
        len(inputs) != 1
        or params.get("keep") != "first"
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
        or not isinstance(outputs, list)
        or len(outputs) != 1
        or not isinstance(duplicates, list)
        or len(duplicates) != 1
    ):
        return None
    key = keys[0]
    source = f"LOCAL_ONLY_{inputs[0]}"
    script_id, fork = node_id + ":mark", node_id + ":fork"
    dest = f"LOCAL_ONLY_{script_id}"
    script = (
        f"[{dest}]:\nNoConcatenate LOAD *, "
        f"If(RowNo()=1 or IsNull([{key}])<>IsNull(Peek('{key}')) or "
        f"[{key}]<>Peek('{key}'),1,0) as [SGM_FIRST_FLAG] Resident [{source}];\n"
        f"Drop Table [{source}];"
    )
    nodes = [
        DataFlowNode(
            script_id,
            "Script",
            {"script": script, "input_order": inputs},
            "parcial",
            ["Validar orden y missing/NULL."],
            list(evidence),
        ),
        DataFlowNode(
            fork, "Fork", {"output_ports": ["DEFAULT", "OPTIONAL_1"]}, "parcial", [], list(evidence)
        ),
    ]
    edges = [DataFlowEdge(script_id, fork, "(interno)")]
    routes = {}
    for i, (dataset, port) in enumerate(
        zip(outputs + duplicates, ["DEFAULT", "OPTIONAL_1"], strict=True)
    ):
        filt, clean = f"{node_id}:filter:{i}", f"{node_id}:clean:{i}"
        nodes.extend(
            [
                DataFlowNode(
                    filt,
                    "Filter",
                    {"expression": f"SGM_FIRST_FLAG = {1 - i}"},
                    "parcial",
                    [],
                    list(evidence),
                ),
                DataFlowNode(
                    clean,
                    "Remove fields",
                    {"names": ["SGM_FIRST_FLAG"]},
                    "parcial",
                    [],
                    list(evidence),
                ),
            ]
        )
        edges.extend(
            [DataFlowEdge(fork, filt, "(interno)", port), DataFlowEdge(filt, clean, "(interno)")]
        )
        routes[dataset.casefold()] = (clean, "DEFAULT")
    return BranchMap(nodes, script_id, routes, edges)
