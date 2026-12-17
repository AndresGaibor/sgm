"""Bucles numéricos SAS de una asignación con solución cerrada."""

import re

from sgm.qlik.dataflow.models import DataFlowNode


def loop_candidate(operator, inputs):
    """Representa solo progresiones con límite y avance explícitos."""
    p = operator.params
    if len(inputs) != 1 or p.get("reason") not in {"DO_WHILE_UNTIL", "DO_LIMITE_NO_CONSTANTE"}:
        return None
    body = p.get("body")
    if not isinstance(body, list) or len(body) != 1:
        return None
    assignment = re.fullmatch(r"(?i)([a-z_]\w*)\s*=\s*\1\s*([+*])\s*([1-9]\d*)", body[0].strip())
    if not assignment:
        return None
    field, op, amount = assignment.groups()
    header = p.get("statement", "")
    count = re.fullmatch(r"(?i)do\s+([a-z_]\w*)\s*=\s*1\s+to\s+([a-z_]\w*)", header)
    if count and op == "+" and count[1].casefold() != field.casefold():
        # SAS ejecuta cero veces si el límite es inferior a uno.
        n = count[2]
        if n.casefold() == field.casefold():
            return None
        iterations = f"RangeMax(0, Floor([{n}]))"
        result = f"[{field}] + {amount} * {iterations}"
        extra = f", {iterations} + 1 as [{count[1]}]"
    else:
        cond = re.fullmatch(
            r"(?i)do\s+(while|until)\s*\(\s*([a-z_]\w*)\s*(<|>=)\s*(\d+)\s*\)",
            header,
        )
        if not cond or cond[2].casefold() != field.casefold():
            return None
        mode, _, comparison, bound = cond.groups()
        if (mode.lower(), comparison, op) == ("until", ">=", "+"):
            iterations = f"RangeMax(1, Ceil(({bound}-[{field}])/{amount}))"
            result = f"[{field}] + {amount} * {iterations}"
        elif (mode.lower(), comparison, op) == ("while", "<", "*") and int(amount) > 1:
            # Los valores no positivos no progresan hacia el límite positivo.
            iterations = f"Ceil(Log({bound}/[{field}])/Log({amount}))"
            result = (
                f"If([{field}]<=0 and [{field}]<{bound}, Null(), "
                f"If([{field}]<{bound}, [{field}]*({amount}^{iterations}), [{field}]))"
            )
        else:
            return None
        extra = ""
    source = f"LOCAL_ONLY_{inputs[0]}"
    dest = f"LOCAL_ONLY_{operator.id}"
    script = (
        f"[{dest}]:\nNoConcatenate LOAD *, {result} as [SGM_LOOP_RESULT]{extra} "
        f"Resident [{source}];\nDrop Field [{field}] From [{dest}];\n"
        f"Rename Field [SGM_LOOP_RESULT] To [{field}];\nDrop Table [{source}];"
    )
    return DataFlowNode(
        operator.id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        [
            "Validar tipos, missing y condiciones de terminación. "
            "Los bucles sin progreso requieren revisión antes de ejecutar."
        ],
        list(operator.evidence),
    )
