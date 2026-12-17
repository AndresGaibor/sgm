"""Mapeos de procesadores Qlik DataFlow con varias propiedades SAS."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Evidence
from sgm.qlik.dataflow.models import DataFlowNode

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def join_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
) -> DataFlowNode | None:
    join_type = params.get("join_type")
    keys = params.get("keys")
    supported = (
        len(input_order) == 2
        and isinstance(join_type, str)
        and join_type in {"inner", "left", "right", "full"}
        and isinstance(keys, list)
        and bool(keys)
        and params.get("condition") is None
        and params.get("modo") != "merge"
        and not params.get("in_flags")
    )
    conditions = []
    if supported:
        for pair in keys:
            if (
                not isinstance(pair, (list, tuple))
                or len(pair) != 2
                or not all(isinstance(key, str) for key in pair)
            ):
                supported = False
                break
            left = pair[0].rsplit(".", 1)[-1]
            right = pair[1].rsplit(".", 1)[-1]
            if not _SIMPLE_FIELD.fullmatch(left) or not _SIMPLE_FIELD.fullmatch(right):
                supported = False
                break
            conditions.append({"left_key": left, "right_key": right})

    if not supported:
        return DataFlowNode(
            id=node_id,
            kind="Pending:join",
            params=deepcopy(params),
            status="pendiente",
            notes=[
                "El mapeo inicial exige dos entradas, llaves simples y un tipo soportado.",
                "MERGE, cross y condiciones arbitrarias quedan pendientes.",
            ],
            evidence=list(evidence),
        )

    return DataFlowNode(
        id=node_id,
        kind="Join",
        params={
            "join_type": join_type,
            "conditions": conditions,
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar cómo se comparan llaves missing SAS y NULL Qlik.",
            "El esquema de salida debe revisarse por campos duplicados y renombrados.",
        ],
        evidence=list(evidence),
    )


def union_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
) -> DataFlowNode | None:
    branches = params.get("columns_by_branch")
    if (
        params.get("outer_union_corr") is True
        and params.get("all") is True
        and params.get("sources") == []
        and isinstance(branches, list)
        and len(branches) == len(input_order) >= 2
        and all(
            isinstance(branch, list)
            and branch
            and all(isinstance(name, str) and _SIMPLE_FIELD.fullmatch(name) for name in branch)
            and len({name.casefold() for name in branch}) == len(branch)
            for branch in branches
        )
    ):
        return DataFlowNode(
            node_id, "Union",
            {
                "union_all": True,
                "input_order": list(input_order),
                "source_params": deepcopy(params),
            },
            "parcial",
            ["OUTER UNION CORR alinea nombres y conserva columnas no comunes. "
             "Validar tipos y missing/NULL en Qlik."],
            list(evidence),
        )
    if (
        len(input_order) >= 2
        and isinstance(params.get("sources"), list)
        and len(params["sources"]) == len(input_order)
        and all(isinstance(name, str) and name for name in params["sources"])
        and set(params) <= {"sources", "outputs"}
    ):
        return DataFlowNode(
            node_id, "Union",
            {
                "union_all": True,
                "input_order": list(input_order),
                "source_params": deepcopy(params),
            },
            "parcial",
            ["SET concatena observaciones. Validar orden, tipos y campos ausentes en Qlik."],
            list(evidence),
        )
    branches = params.get("columns_by_branch")
    supported = (
        len(input_order) >= 2
        and isinstance(params.get("all"), bool)
        and params.get("sources") == []
        and params.get("op") is None
        and not params.get("outer_union_corr")
        and isinstance(branches, list)
        and len(branches) == len(input_order)
    )
    columns = []
    if supported:
        for branch in branches:
            if (
                not isinstance(branch, list)
                or not branch
                or not all(
                    isinstance(column, str) and _SIMPLE_FIELD.fullmatch(column)
                    for column in branch
                )
                or len({column.casefold() for column in branch}) != len(branch)
            ):
                supported = False
                break
            normalized = [column.casefold() for column in branch]
            if columns and normalized != [column.casefold() for column in columns]:
                supported = False
                break
            columns = branch

    if not supported:
        return None

    return DataFlowNode(
        id=node_id,
        kind="Union",
        params={
            "union_all": params["all"],
            "columns": list(columns),
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar tipos, NULL y eliminación de duplicados en Qlik DataFlow."
        ],
        evidence=list(evidence),
    )


def sort_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    positional_fields: list[str] | None = None,
) -> DataFlowNode | None:
    keys = params.get("by")
    if (
        isinstance(keys, list)
        and keys
        and all(isinstance(key, str) and key.isdecimal() for key in keys)
        and positional_fields
        and all(1 <= int(key) <= len(positional_fields) for key in keys)
    ):
        keys = [positional_fields[int(key) - 1] for key in keys]
    descending = params.get("descending")
    inputs = params.get("inputs")
    valid_declared_input = (
        inputs is None
        or inputs == []
        or isinstance(inputs, list)
        and len(inputs) == 1
        and isinstance(inputs[0], str)
        and bool(inputs[0])
    )
    graph_input = len(input_order) == 1 and valid_declared_input
    dataset_input = (
        not input_order
        and isinstance(inputs, list)
        and len(inputs) == 1
        and isinstance(inputs[0], str)
        and bool(inputs[0])
    )
    if descending is None and isinstance(keys, list):
        descending = [False] * len(keys)
    supported = (
        (graph_input or dataset_input)
        and isinstance(keys, list)
        and bool(keys)
        and all(
            isinstance(key, str)
            and key.casefold() != "_all_"
            and _SIMPLE_FIELD.fullmatch(key)
            for key in keys
        )
        and len({key.casefold() for key in keys}) == len(keys)
        and isinstance(descending, list)
        and len(descending) == len(keys)
        and all(isinstance(direction, bool) for direction in descending)
    )
    if not supported:
        return None

    return DataFlowNode(
        id=node_id,
        kind="Sort",
        params={
            "fields": [
                {
                    "name": key,
                    "order": "descending" if direction else "ascending",
                }
                for key, direction in zip(keys, descending, strict=True)
            ],
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar la colación de caracteres y el orden de missing SAS frente a Qlik.",
            "No se ha demostrado estabilidad de filas con claves empatadas.",
        ],
        evidence=list(evidence),
    )


def distinct_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
) -> DataFlowNode | None:
    names = params.get("by")
    if (
        params.get("sql_distinct_projection") is not True
        or len(input_order) != 1
        or not isinstance(names, list)
        or not names
        or not all(isinstance(name, str) and _SIMPLE_FIELD.fullmatch(name) for name in names)
        or len({name.casefold() for name in names}) != len(names)
    ):
        return None

    return DataFlowNode(
        id=node_id,
        kind="Select fields",
        params={
            "mode": "keep",
            "names": list(names),
            "distinct": True,
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar cómo Qlik compara NULL y los valores missing de SAS "
            "al quitar duplicados."
        ],
        evidence=list(evidence),
    )
