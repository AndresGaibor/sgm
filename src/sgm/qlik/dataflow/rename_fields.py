"""Renombrado sin enumerar columnas mediante cálculo y eliminación."""

from __future__ import annotations

import re

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def rename_fields_nodes(
    node_id: str, params: dict, evidence: list[Evidence]
) -> list[DataFlowNode] | None:
    """Solo acepta pares independientes; las colisiones con la fuente quedan por validar."""
    pairs = params.get("pairs")
    if not isinstance(pairs, list) or not pairs or not all(
        isinstance(pair, (list, tuple))
        and len(pair) == 2
        and all(isinstance(name, str) and _FIELD.fullmatch(name) for name in pair)
        for pair in pairs
    ):
        return None
    old = [pair[0].casefold() for pair in pairs]
    new = [pair[1].casefold() for pair in pairs]
    if len(set(old)) != len(old) or len(set(new)) != len(new) or set(old) & set(new):
        return None
    return [
        DataFlowNode(
            node_id + ":calculate",
            "Calculate fields",
            {"fields": [{"name": dest, "expression": f"[{src}]"} for src, dest in pairs]},
            "parcial",
            ["Validar que los destinos no existan en la fuente y que se preserve el tipo."],
            list(evidence),
        ),
        DataFlowNode(
            node_id + ":remove",
            "Remove fields",
            {"names": [pair[0] for pair in pairs]},
            "parcial",
            ["Retira los nombres anteriores y conserva los demás campos."],
            list(evidence),
        ),
    ]
