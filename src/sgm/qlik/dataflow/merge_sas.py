"""Candidato MERGE BY con numeraciÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n y retenciÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n por grupo."""

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode
from sgm.qlik.dataflow.update_script import update_script


def merge_candidate(
    node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]
) -> DataFlowNode | None:
    """Genera un candidato con campos separados por fuente y posiciÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â³n BY."""
    keys, sources = params.get("by"), params.get("sources")
    if (
        params.get("modo")
        or params.get("condition")
        or params.get("join_type") != "full"
        or len(inputs) not in {2, 3}
        or not isinstance(sources, list)
        or len(sources) != len(inputs)
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
    ):
        return None
    key = keys[0]
    flags = params.get("in_flags") or []
    if flags and (
        not isinstance(flags, list)
        or len(flags) != len(inputs)
        or not all(isinstance(f, str) and re.fullmatch(r"[A-Za-z_]\w*", f) for f in flags)
    ):
        return None
    prefix = "SGM_M_" + re.sub(r"[^A-Za-z0-9_]", "_", node_id)
    lines = []
    tables = []
    for i, source in enumerate(inputs):
        table = f"{prefix}_{i}"
        tables.append(table)
        src = f"LOCAL_ONLY_{source}"
        lines.extend(
            [
                "LET vSgmFields='';",
                f"FOR vSgmI=1 TO NoOfFields('{src}')",
                f"LET vSgmF=FieldName($(vSgmI),'{src}');",
                f"IF Upper('$(vSgmF)') <> Upper('{key}') THEN",
                f"LET vSgmFields='$(vSgmFields), [' & '$(vSgmF)' & "
                f"'] as [{prefix}_{i}_' & '$(vSgmF)' & ']';",
                "ENDIF\nNEXT vSgmI",
                f"[{table}]:\nNoConcatenate LOAD [{key}] $(vSgmFields), "
                f"If(RowNo()=1 or IsNull([{key}])<>IsNull(Peek('{key}')) or "
                f"[{key}]<>Peek('{key}'),1,Peek('SGM_SEQ')+1) as SGM_SEQ, "
                f"1 as [{prefix}_P{i}] Resident [{src}] Order By [{key}];",
            ]
        )
    for table in tables[1:]:
        lines.append(f"Outer Join ([{tables[0]}]) LOAD * Resident [{table}];")
    # El indice de fila conserva el ultimo valor por fuente.
    joined = tables[0]
    carried = prefix + "_carry"
    lines.append("LET vSgmCarry='';")
    for i, source in enumerate(inputs):
        src = f"LOCAL_ONLY_{source}"
        lines.extend(
            [
                f"FOR vSgmI=1 TO NoOfFields('{src}')",
                f"LET vSgmF=FieldName($(vSgmI),'{src}');",
                f"IF Upper('$(vSgmF)') <> Upper('{key}') THEN",
                f"LET vSgmCarry='$(vSgmCarry), If(Not IsNull([{prefix}_P{i}]), "
                f"[{prefix}_{i}_' & '$(vSgmF)' & '], "
                f"If([{key}]=Peek('{key}'), Peek('{prefix}_C{i}_' & '$(vSgmF)' & '), Null())) "
                f"as [{prefix}_C{i}_' & '$(vSgmF)' & ']';",
                "ENDIF\nNEXT vSgmI",
            ]
        )
    carried = prefix + "_carry"
    for i in range(len(inputs)):
        lines.append(
            f"LET vSgmCarry='$(vSgmCarry), If(Not IsNull([{prefix}_P{i}]), 1, "
            f"If([{key}]=Peek('{key}'), Peek('{prefix}_G{i}'), 0)) as [{prefix}_G{i}]';"
        )
    lines.append(
        f"[{carried}]:\nNoConcatenate LOAD * $(vSgmCarry) Resident [{joined}] "
        f"Order By [{key}], SGM_SEQ;"
    )
    lines.append("LET vSgmResult='';")
    for i, source in enumerate(inputs):
        src = f"LOCAL_ONLY_{source}"
        lines.extend(
            [
                f"FOR vSgmI=1 TO NoOfFields('{src}')",
                f"LET vSgmF=FieldName($(vSgmI),'{src}');",
                f"IF Upper('$(vSgmF)') <> Upper('{key}') THEN",
            ]
        )
        # Los campos compartidos respetan el orden de fuentes.
        for j in range(i):
            prev = f"LOCAL_ONLY_{inputs[j]}"
            lines.append(f"IF FieldNumber('$(vSgmF)','{prev}')=0 THEN")
        expr = f"[{prefix}_C{i}_' & '$(vSgmF)' & ']"
        for j in range(i + 1, len(inputs)):
            nxt = f"LOCAL_ONLY_{inputs[j]}"
            lines.extend(
                [
                    f"IF FieldNumber('$(vSgmF)','{nxt}')>0 THEN",
                    f"LET vSgmExpr='If(Not IsNull([{prefix}_P{j}]), "
                    f"[{prefix}_C{j}_' & '$(vSgmF)' & '], ' & '$(vSgmExpr)' & ')';",
                    "ENDIF",
                ]
            )
        # La expresion inicial precede a las reglas de prioridad.
        lines.insert(len(lines) - 3 * (len(inputs) - i - 1), f"LET vSgmExpr='{expr}';")
        lines.append("LET vSgmResult='$(vSgmResult), $(vSgmExpr) as [' & '$(vSgmF)' & ']';")
        lines.extend(["ENDIF"] * (i + 1))
        lines.append("NEXT vSgmI")
    for i, flag in enumerate(flags):
        lines.append(f"LET vSgmResult='$(vSgmResult), [{prefix}_G{i}] as [{flag}]';")
    dest = f"LOCAL_ONLY_{node_id}"
    lines.extend(
        [
            f"[{dest}]:\nNoConcatenate LOAD [{key}] $(vSgmResult) Resident [{carried}] "
            f"Order By [{key}], SGM_SEQ;",
            f"Drop Tables [{carried}], {', '.join('[' + t + ']' for t in tables)}, "
            f"{', '.join('[LOCAL_ONLY_' + s + ']' for s in inputs)};",
        ]
    )
    return DataFlowNode(
        node_id,
        "Script",
        {"script": "\n".join(lines), "input_order": inputs},
        "parcial",
        ["Candidato MERGE BY. Validar campos comunes, retencion, IN y missing en Qlik."],
        list(evidence),
    )


def update_candidate(node_id: str, params: dict, evidence: list[Evidence], inputs: list[str]):
    """UPDATE de dos tablas y clave simple."""
    keys, sources = params.get("by"), params.get("sources")
    if (
        params.get("modo") != "update"
        or params.get("updatemode") is not False
        or len(inputs) != 2
        or not isinstance(sources, list)
        or len(sources) != 2
        or not isinstance(keys, list)
        or len(keys) != 1
        or not isinstance(keys[0], str)
        or not re.fullmatch(r"[A-Za-z_]\w*", keys[0])
    ):
        return None
    return update_script(node_id, keys[0], inputs, evidence)
