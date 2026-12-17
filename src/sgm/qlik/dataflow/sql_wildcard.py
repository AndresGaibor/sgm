"""Proyección de la fuente izquierda de un JOIN SQL."""

import re

from sgm.qlik.dataflow.models import DataFlowNode


def left_projection(node_id, assignments, qualifiers, input_order, evidence):
    """Proyecta alias.* conservando los nombres de la entrada izquierda."""
    if len(input_order) < 2 or not isinstance(assignments, list) or len(assignments) != 1:
        return None
    item = assignments[0]
    if not isinstance(item, dict) or item.get("target") != "*":
        return None
    expression = item.get("expression")
    if not isinstance(expression, str) or not re.fullmatch(r"[A-Za-z_]\w*\.\*", expression):
        return None
    if expression[:-2].casefold() not in qualifiers:
        return None
    source = "LOCAL_ONLY_" + input_order[0]
    joined = "LOCAL_ONLY_" + node_id.rsplit(":step:", 1)[0]
    dest = "LOCAL_ONLY_" + node_id
    script = (
        f"LET vSgmFields='';\nFOR vSgmI=1 TO NoOfFields('{source}')\n"
        f"LET vSgmFields='$(vSgmFields)' & If($(vSgmI)=1,'',',') & "
        f"'[' & FieldName($(vSgmI),'{source}') & ']';\nNEXT vSgmI\n"
        f"[{dest}]:\nNoConcatenate LOAD $(vSgmFields) Resident [{joined}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script},
        "parcial",
        ["Validar nombres de tabla Resident y esquema izquierdo del JOIN."],
        list(evidence),
    )
