"""Colas LAG/DIF de una posición para DATA step."""

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode


def lag_node(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """Representa una llamada simple con una cola independiente."""
    if len(inputs) != 1 or params.get("reason") != "lag":
        return None
    target = params.get("target")
    expression = params.get("expression")
    if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z_]\w*", target):
        return None
    if not isinstance(expression, str):
        return None
    call = re.fullmatch(r"(?i)(lag1?|dif1?)\s*\(\s*([A-Za-z_]\w*)\s*\)", expression)
    if not call:
        return None
    function, field = call.groups()
    if target.casefold() == field.casefold():
        return None
    condition = params.get("condition")
    predicate = None
    if condition is not None:
        if not isinstance(condition, str):
            return None
        match = re.fullmatch(r"([A-Za-z_]\w*)\s*(>=|<=|<>|>|<|=)\s*([+-]?\d+)", condition)
        if not match:
            return None
        name, op, value = match.groups()
        predicate = f"[{name}] {op} {value}"
    source = f"LOCAL_ONLY_{inputs[0]}"
    dest = f"LOCAL_ONLY_{node_id}"
    temp = "SGM_QUEUE_" + re.sub(r"[^A-Za-z0-9_]", "_", node_id)
    previous = "Peek('SGM_QUEUE_VALUE')"
    result = previous if function.lower().startswith("lag") else f"[{field}] - {previous}"
    if predicate:
        result = f"If({predicate}, {result}, Null())"
        queue = f"If({predicate}, [{field}], {previous})"
    else:
        queue = f"[{field}]"
    script = (
        f"[{temp}]:\nNoConcatenate LOAD *, {result} as [{target}], "
        f"{queue} as [SGM_QUEUE_VALUE] Resident [{source}];\n"
        f"[{dest}]:\nNoConcatenate LOAD * Resident [{temp}];\n"
        f"Drop Field [SGM_QUEUE_VALUE] From [{dest}];\nDrop Tables [{temp}], [{source}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        [
            "Validar orden, ausencia de auxiliares y representación de missing/NULL. "
            "La cola avanza solo cuando se evalúa la llamada SAS."
        ],
        list(evidence),
    )
