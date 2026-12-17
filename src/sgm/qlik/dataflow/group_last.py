"""Selección LAST de una única clave BY en una tabla SAS ordenada."""

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode


def running_total_node(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Suma retenida sin BY con contribución numérica simple."""
    program = params.get("programa")
    if (
        len(inputs) != 1
        or params.get("reason") != "by_group"
        or params.get("by") != []
        or not isinstance(program, list)
        or len(program) != 1
        or not isinstance(program[0], dict)
        or program[0].get("op") != "suma"
    ):
        return None
    target, value = program[0].get("target"), program[0].get("expr")
    if (
        not isinstance(target, str)
        or not re.fullmatch(r"[A-Za-z_]\w*", target)
        or not isinstance(value, str)
        or not re.fullmatch(r"[A-Za-z_]\w*|\d+", value)
        or target.casefold() == value.casefold()
    ):
        return None
    source, dest = f"LOCAL_ONLY_{inputs[0]}", f"LOCAL_ONLY_{node_id}"
    contribution = value if value.isdecimal() else f"Alt([{value}], 0)"
    script = (
        f"{dest}:\nNoConcatenate LOAD *, "
        f"RangeSum(Peek('{target}'), {contribution}) as [{target}] "
        f"Resident [{source}];\nDrop Table [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        ["Validar orden, tipo numérico, missing y ausencia del campo destino."],
        list(evidence),
    )


def first_distinct_node(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """NODUPKEY sobre entrada ordenada por una clave explícita."""
    keys = params.get("by")
    if (
        len(inputs) != 1
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
        or params.get("keep") != "first"
        or params.get("duplicate_outputs")
    ):
        return None
    key = keys[0]
    source, dest = f"LOCAL_ONLY_{inputs[0]}", f"LOCAL_ONLY_{node_id}"
    temp = f"SGM_DISTINCT_{node_id}"
    script = (
        f"{temp}:\nNoConcatenate LOAD *, "
        f"If(RowNo()=1 or IsNull([{key}])<>IsNull(Peek('{key}')) or "
        f"([{key}]<>Peek('{key}')), 1, 0) as [SGM_FIRST_FLAG] "
        f"Resident [{source}];\n"
        f"{dest}:\nNoConcatenate LOAD * Resident [{temp}] Where [SGM_FIRST_FLAG]=1;\n"
        f"Drop Field [SGM_FIRST_FLAG] From [{dest}];\nDrop Tables [{temp}], [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        [
            "Validar estabilidad de empates, orden SAS, missing/NULL y colisiones. "
            "La selección depende del orden de entrada al script."
        ],
        list(evidence),
    )


def last_group_node(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Selecciona la última fila por grupo usando el orden de entrada del flujo."""
    keys, program = params.get("by"), params.get("programa")
    if (
        len(inputs) != 1
        or params.get("reason") != "by_group"
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
        or not isinstance(program, list)
        or len(program) != 1
        or not isinstance(program[0], dict)
        or program[0].get("op") != "filtra"
        or str(program[0].get("cond", "")).casefold() != f"last.{keys[0]}".casefold()
    ):
        return None
    key = keys[0]
    source = f"LOCAL_ONLY_{inputs[0]}"
    target = f"LOCAL_ONLY_{node_id}"
    # El índice conserva el orden original. La carga inversa compara con la fila siguiente.
    script = (
        f"SGM_INDEX_{node_id}:\nNoConcatenate LOAD *, RowNo() as [SGM_ROW_INDEX] "
        f"Resident [{source}];\n"
        f"SGM_REVERSE_{node_id}:\nNoConcatenate LOAD *, "
        f"If(RowNo()=1 or IsNull([{key}])<>IsNull(Peek('{key}')) or "
        f"([{key}]<>Peek('{key}')), 1, 0) as [SGM_LAST_FLAG] "
        f"Resident [SGM_INDEX_{node_id}] Order By [SGM_ROW_INDEX] Desc;\n"
        f"{target}:\nNoConcatenate LOAD * Resident [SGM_REVERSE_{node_id}] "
        f"Where [SGM_LAST_FLAG]=1 Order By [SGM_ROW_INDEX];\n"
        f"Drop Fields [SGM_ROW_INDEX], [SGM_LAST_FLAG] From [{target}];\n"
        f"Drop Tables [SGM_INDEX_{node_id}], [SGM_REVERSE_{node_id}], [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        [
            "Requiere entrada agrupada por BY, auxiliares libres y validación de "
            "orden y missing/NULL en Qlik."
        ],
        list(evidence),
    )


def running_group_node(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Acumulador SUM SAS reiniciado en FIRST de una clave, con orden de entrada preservado."""
    keys, program = params.get("by"), params.get("programa")
    if (
        len(inputs) != 1
        or params.get("reason") != "by_group"
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
        or not isinstance(program, list)
        or not all(isinstance(p, dict) for p in program)
    ):
        return None
    statements = list(program)
    retained = statements.pop(0) if statements and statements[0].get("op") == "retain" else None
    if len(statements) != 2:
        return None
    reset, add = statements
    target, value = add.get("target"), add.get("expr")
    key = keys[0]
    if (
        reset.get("op") != "si"
        or str(reset.get("cond", "")).casefold() != f"first.{key}".casefold()
        or reset.get("target") != target
        or reset.get("expr") != "0"
        or add.get("op") != "suma"
        or not isinstance(target, str)
        or not re.fullmatch(r"[A-Za-z_]\w*", target)
        or not isinstance(value, str)
        or not re.fullmatch(r"[A-Za-z_]\w*|\d+", value)
        or target.casefold() in {key.casefold(), value.casefold()}
        or retained
        and (retained.get("names") != [target] or retained.get("valor") != "0")
    ):
        return None
    key_change = f"IsNull([{key}])<>IsNull(Peek('{key}')) or [{key}]<>Peek('{key}')"
    contribution = value if value.isdecimal() else f"Alt([{value}], 0)"
    source, dest = f"LOCAL_ONLY_{inputs[0]}", f"LOCAL_ONLY_{node_id}"
    script = (
        f"{dest}:\nNoConcatenate LOAD *, "
        f"If(RowNo()=1 or {key_change}, {contribution}, "
        f"RangeSum(Peek('{target}'), {contribution})) as [{target}] "
        f"Resident [{source}];\nDrop Table [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        [
            "Requiere orden BY, acumulador ausente en entrada y conversión "
            "de missing numérico a NULL verificada."
        ],
        list(evidence),
    )
