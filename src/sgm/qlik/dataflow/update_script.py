"""UPDATE SAS de una transacción con llave simple como candidato Qlik Script."""

import re

from sgm.qlik.dataflow.models import DataFlowNode


def update_script(node_id, key, inputs, evidence):
    """Conserva campos del maestro y aplica valores no missing de la transacción."""
    source, trans = (f"LOCAL_ONLY_{item}" for item in inputs)
    dest = f"LOCAL_ONLY_{node_id}"
    temp = "SGM_U_" + re.sub(r"[^A-Za-z0-9_]", "_", node_id)
    script = (
        f"LET vSgmFields='';\nFOR vSgmI=1 TO NoOfFields('{trans}')\n"
        f"LET vSgmF=FieldName($(vSgmI),'{trans}');\n"
        f"IF Upper('$(vSgmF)') <> Upper('{key}') THEN\n"
        f"LET vSgmFields='$(vSgmFields), [' & '$(vSgmF)' & '] as [{temp}_' & '$(vSgmF)' & ']';\n"
        "ENDIF\nNEXT vSgmI\n"
        f"[{temp}]:\nNoConcatenate LOAD [{key}] $(vSgmFields) Resident [{trans}];\n"
        f"[{temp}_join]:\nNoConcatenate LOAD * Resident [{source}];\n"
        f"Outer Join ([{temp}_join]) LOAD * Resident [{temp}];\n"
        "LET vSgmUpdates='';\n"
        f"FOR vSgmI=1 TO NoOfFields('{source}')\n"
        f"LET vSgmF=FieldName($(vSgmI),'{source}');\n"
        f"IF Upper('$(vSgmF)') = Upper('{key}') THEN\n"
        "LET vSgmUpdates='$(vSgmUpdates), [' & '$(vSgmF)' & ']';\n"
        "ELSE\n"
        f"LET vSgmUpdates='$(vSgmUpdates), If(Not IsNull([{temp}_' & '$(vSgmF)' & "
        "']) and Len(Trim(["
        + temp
        + "_' & '$(vSgmF)' & ']))>0, ["
        + temp
        + "_' & '$(vSgmF)' & '], [' & '$(vSgmF)' & ']) as [' & '$(vSgmF)' & ']';\n"
        "ENDIF\nNEXT vSgmI\n"
        f"[{dest}]:\nNoConcatenate LOAD $(vSgmUpdates) Resident [{temp}_join];\n"
        f"Drop Tables [{temp}_join], [{temp}], [{source}], [{trans}];"
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": script, "input_order": inputs},
        "parcial",
        ["Validar claves únicas, tipos, columnas nuevas y missing en Qlik."],
        list(evidence),
    )
