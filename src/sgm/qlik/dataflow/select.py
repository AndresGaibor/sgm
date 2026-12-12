"""Selección y renombrado DataFlow cuando la IR demuestra el esquema de entrada."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _pending(node_id: str, params: dict[str, Any], evidence: list[Evidence], reason: str):
    return DataFlowNode(
        id=node_id,
        kind="Select fields",
        params=params,
        status="pendiente",
        notes=[reason],
        evidence=list(evidence),
    )


def remove_fields_node(
    node_id: str, params: dict[str, Any], evidence: list[Evidence], input_order: list[str]
) -> DataFlowNode:
    names = params.get("names")
    if (
        not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) and _FIELD.fullmatch(name) for name in names)
        or len({name.casefold() for name in names}) != len(names)
    ):
        return _pending(
            node_id, params, evidence, "DROP requiere nombres de campo simples y únicos."
        )
    return DataFlowNode(
        id=node_id,
        kind="Remove fields",
        params={
            "names": list(names),
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Qlik Remove fields elimina los campos seleccionados; el esquema no está demostrado, "
            "así que la existencia de cada campo y que el resultado conserve columnas deben "
            "validarse en la fuente."
        ],
        evidence=list(evidence),
    )


def node_with_schema(
    node_id: str,
    kind: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    input_fields: list[str] | None,
) -> DataFlowNode | None:
    """Devuelve un mapeo basado en esquema; None conserva el comportamiento sin esquema."""
    if not input_fields:
        return None
    if not all(isinstance(name, str) and _FIELD.fullmatch(name) for name in input_fields):
        return _pending(
            node_id, params, evidence, "El esquema de entrada tiene campos inválidos o ambiguos."
        )
    names = [name.casefold() for name in input_fields]
    if len(names) != len(set(names)):
        return _pending(
            node_id, params, evidence, "El esquema de entrada tiene campos inválidos o ambiguos."
        )

    output_fields = list(input_fields)
    mapped_params = dict(params)
    if kind == "select":
        selected = params.get("names")
        if (
            not isinstance(selected, list)
            or not selected
            or not all(isinstance(name, str) and _FIELD.fullmatch(name) for name in selected)
        ):
            return _pending(
                node_id, params, evidence, "La selección requiere nombres simples explícitos."
            )
        selected_keys = [name.casefold() for name in selected]
        if len(selected_keys) != len(set(selected_keys)) or not set(selected_keys) <= set(names):
            return _pending(
                node_id,
                params,
                evidence,
                "La selección refiere campos ausentes o repetidos en el esquema.",
            )
        if params.get("mode") == "drop":
            dropped = set(selected_keys)
            output_fields = [name for name in input_fields if name.casefold() not in dropped]
            if not output_fields:
                return _pending(
                    node_id, params, evidence, "DROP dejaría el flujo sin campos seleccionables."
                )
            mapped_params.update(mode="keep", names=output_fields)
        elif params.get("mode") == "keep":
            output_fields = list(selected)
        else:
            return _pending(node_id, params, evidence, "Modo de selección no reconocido.")
    elif kind == "rename":
        pairs = params.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            return _pending(node_id, params, evidence, "RENAME requiere pares explícitos.")
        renames = {}
        for pair in pairs:
            if (
                not isinstance(pair, (list, tuple))
                or len(pair) != 2
                or not all(isinstance(name, str) and _FIELD.fullmatch(name) for name in pair)
            ):
                return _pending(
                    node_id, params, evidence, "RENAME contiene nombres de campo no válidos."
                )
            old, new = pair
            if old.casefold() not in names or old.casefold() in renames:
                return _pending(
                    node_id, params, evidence, f"RENAME no resuelve el origen {old} en el esquema."
                )
            renames[old.casefold()] = new
        output_fields = [renames.get(name.casefold(), name) for name in input_fields]
        output_keys = [name.casefold() for name in output_fields]
        if len(output_keys) != len(set(output_keys)):
            return _pending(
                node_id, params, evidence, "RENAME crea colisiones de nombres de campo."
            )
        mapped_params = {"mode": "keep", "names": list(input_fields), "pairs": pairs}
    else:
        return None

    mapped_params.update(input_order=list(input_order), source_params=dict(params))
    return DataFlowNode(
        id=node_id,
        kind="Select fields",
        params=mapped_params,
        status="parcial",
        notes=[
            "El esquema de entrada está demostrado; falta validar la configuración en "
            "Qlik DataFlow."
        ],
        evidence=list(evidence),
    )


def output_fields(node: DataFlowNode) -> list[str] | None:
    """Nombres posteriores a un Select fields resuelto; otros nodos invalidan el esquema."""
    names = node.params.get("names")
    pairs = node.params.get("pairs", [])
    if (
        node.kind != "Select fields"
        or node.status != "parcial"
        or not isinstance(names, list)
        or not all(isinstance(name, str) for name in names)
        or not isinstance(pairs, list)
        or not all(
            isinstance(pair, (list, tuple))
            and len(pair) == 2
            and all(isinstance(name, str) for name in pair)
            for pair in pairs
        )
    ):
        return None
    renames = {pair[0].casefold(): pair[1] for pair in pairs}
    return [renames.get(name.casefold(), name) for name in names]
