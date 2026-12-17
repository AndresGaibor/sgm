"""Frecuencia unidimensional terminal de PROC FREQ para DataFlow."""

import re

from sgm.ir.models import Operator
from sgm.qlik.dataflow.models import DataFlowNode

# SAS/STAT User's Guide, Output Data Sets y Missing Values.
_PATTERN = re.compile(
    r"(?i)\s*PROC\s+FREQ\s+DATA\s*=\s*([\w.]+)\s*;\s*"
    r"TABLES\s+([A-Za-z_]\w*)\s*/\s*(MISSING\s+)?OUT\s*=\s*([\w.]+)\s*;?\s*"
)
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def frequency_nodes(operator: Operator, inputs: list[str], graph) -> list[DataFlowNode] | None:
    """Mapea una sola tabla sin pesos, formatos ni consumidores posteriores."""
    if operator.params.get("pending_code") != "P-FREQ-OUT-SIN-PAGINA" or len(inputs) != 1:
        return None
    match = _PATTERN.fullmatch(str(operator.params.get("statement", "")))
    if not match:
        return None
    dataset, field, _, output = match.groups()
    if field.casefold() in {"count", "percent"} or not all(
        _NAME.fullmatch(part) for name in (dataset, output) for part in name.split(".")
    ):
        return None
    declared = operator.params.get("inputs", [])
    if len(declared) != 1 or (
        declared[0].rsplit(".", 1)[-1].casefold() != dataset.rsplit(".", 1)[-1].casefold()
    ):
        return None
    # La IR no enlaza OUT=; no emitir si otra operación podría consumir esa tabla.
    def same_dataset(value: object) -> bool:
        return isinstance(value, str) and value.rsplit(".", 1)[-1].casefold() == (
            output.rsplit(".", 1)[-1].casefold()
        )

    if any(
        op.id != operator.id and (
            same_dataset(op.params.get("dataset"))
            or any(same_dataset(x) for x in op.params.get("inputs", []))
        ) for op in graph.operators()
    ):
        return None
    source = f"LOCAL_ONLY_{inputs[0]}"
    prefix = f"SGM_FREQ_{operator.id}"
    # MISSING incluye todos los grupos. Sin MISSING se conserva la frecuencia missing
    # en una fila separada con porcentaje ausente, según el contrato SAS.
    include_missing = bool(match.group(3))
    if include_missing:
        script = (
            f"[{prefix}_G]: NoConcatenate LOAD [{field}], Count(1) as [COUNT] "
            f"Resident [{source}] Group By [{field}];\n"
            f"[{prefix}_T]: NoConcatenate LOAD Count(1) as [{prefix}_N] Resident [{source}];\n"
            f"Join ([{prefix}_G]) LOAD [{prefix}_N] Resident [{prefix}_T];\n"
            f"[LOCAL_ONLY_{operator.id}]: NoConcatenate LOAD [{field}], [COUNT], "
            f"100 * [COUNT] / [{prefix}_N] as [PERCENT] Resident [{prefix}_G];\n"
            f"Drop Tables [{prefix}_G], [{prefix}_T];"
        )
    else:
        script = (
            f"[{prefix}_G]: NoConcatenate LOAD [{field}], Count(1) as [COUNT] "
            f"Resident [{source}] Group By [{field}];\n"
            f"[{prefix}_T]: NoConcatenate LOAD Count(1) as [{prefix}_N] "
            f"Resident [{source}] Where Not IsNull([{field}]);\n"
            f"Join ([{prefix}_G]) LOAD [{prefix}_N] Resident [{prefix}_T];\n"
            f"[LOCAL_ONLY_{operator.id}]: NoConcatenate LOAD [{field}], [COUNT], "
            f"If(IsNull([{field}]), Null(), 100 * [COUNT] / [{prefix}_N]) as [PERCENT] "
            f"Resident [{prefix}_G];\nDrop Tables [{prefix}_G], [{prefix}_T];"
        )
    return [
        DataFlowNode(operator.id, "Script", {"script": script, "input_order": inputs}, "parcial",
                     ["Validar missing SAS, blancos, formatos y tablas Resident en Qlik."],
                     list(operator.evidence)),
        DataFlowNode(
            f"{operator.id}.freqout", "Target", {"dataset": output}, "parcial",
            ["Salida terminal PROC FREQ; configurar destino real."], list(operator.evidence),
        ),
    ]
