"""Mapeo acotado de agregados con esquema tipado explícito en la IR."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from sgm.ir.models import Column, Evidence
from sgm.qlik_dataflow_models import DataFlowNode

_SIMPLE_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_AGGREGATE = re.compile(r"(?i)^(SUM|AVG|MEAN)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)$")
_COUNT_STAR = re.compile(r"(?i)^COUNT\s*\(\s*\*\s*\)$")
_COUNT_FIELD = re.compile(r"(?i)^COUNT\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s*\)$")
_NUMERIC_TYPES = {"integer", "long", "double", "bigdecimal"}
_GROUP_TYPES = _NUMERIC_TYPES | {"string", "date", "boolean"}


def aggregate_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    input_schema: list[Column] | None,
    input_kind: str | None = None,
) -> DataFlowNode:
    """Mapea SUM/AVG/MEAN sobre campos tipados y claves simples demostradas."""
    if len(input_order) != 1:
        return _pending(node_id, params, evidence, "El agregado requiere exactamente una entrada.")
    aggregations = params.get("aggregations")
    expressions = (
        [
            item["expression"]
            for item in aggregations
            if isinstance(item, dict) and isinstance(item.get("expression"), str)
        ]
        if isinstance(aggregations, list)
        else []
    )
    if any(_COUNT_STAR.fullmatch(expression.strip()) for expression in expressions):
        return _count_star_script_node(
            node_id, params, evidence, input_order, input_kind, aggregations
        )
    if not input_schema:
        return _pending(
            node_id, params, evidence, "Falta un esquema de entrada con tipos demostrados en la IR."
        )
    if len({column.name.casefold() for column in input_schema}) != len(input_schema):
        return _pending(
            node_id, params, evidence, "El esquema de entrada tiene nombres de campo ambiguos."
        )
    if params.get("pendiente"):
        return _pending(
            node_id, params, evidence, "El agregado requiere remezcla SAS no soportada."
        )

    if any(_COUNT_FIELD.fullmatch(expression.strip()) for expression in expressions):
        return _pending(
            node_id,
            params,
            evidence,
            "SAS COUNT(campo) omite los valores missing SAS; Qlik Aggregate no documenta si Count "
            "omite NULL/vacío y la fuente no demuestra su representación.",
        )

    fields = {column.name.casefold(): column for column in input_schema}
    groups = params.get("group_by")
    if (
        not isinstance(groups, list)
        or not groups
        or not all(isinstance(name, str) and _SIMPLE_FIELD.fullmatch(name) for name in groups)
        or len({name.casefold() for name in groups}) != len(groups)
    ):
        return _pending(
            node_id, params, evidence, "Se requieren claves de grupo simples y explícitas."
        )

    group_outputs = params.get("group_outputs")
    if not isinstance(group_outputs, list) or len(group_outputs) != len(groups):
        return _pending(
            node_id, params, evidence, "La IR no demuestra la salida de cada clave de grupo."
        )
    for name, output in zip(groups, group_outputs, strict=True):
        if (
            not isinstance(output, dict)
            or not isinstance(output.get("expression"), str)
            or output["expression"].casefold() != name.casefold()
            or not isinstance(output.get("alias"), str)
            or output["alias"].casefold() != name.casefold()
        ):
            return _pending(
                node_id, params, evidence, "La salida de grupo no coincide con su clave SAS."
            )
        column = fields.get(name.casefold())
        if not _typed_as(column, _GROUP_TYPES):
            return _pending(
                node_id, params, evidence, f"Falta un tipo demostrado para la clave {name}."
            )

    if not isinstance(aggregations, list) or not aggregations:
        return _pending(node_id, params, evidence, "La IR no declara agregaciones traducibles.")
    mapped = []
    types = {name: fields[name.casefold()].type for name in groups}
    outputs = set(groups_name.casefold() for groups_name in groups)
    for aggregation in aggregations:
        expression = aggregation.get("expression") if isinstance(aggregation, dict) else None
        alias = aggregation.get("alias") if isinstance(aggregation, dict) else None
        match = _AGGREGATE.fullmatch(expression) if isinstance(expression, str) else None
        if not match or not isinstance(alias, str) or not _SIMPLE_FIELD.fullmatch(alias):
            return _pending(
                node_id,
                params,
                evidence,
                "Solo se mapean SUM, AVG o MEAN sobre un campo simple con alias explícito.",
            )
        field = match.group(2)
        column = fields.get(field.casefold())
        if not _typed_as(column, _NUMERIC_TYPES):
            return _pending(
                node_id, params, evidence, f"Falta un tipo numérico demostrado para {field}."
            )
        if alias.casefold() in outputs:
            return _pending(
                node_id, params, evidence, "Los nombres de salida del agregado deben ser únicos."
            )
        outputs.add(alias.casefold())
        types[field] = column.type
        mapped.append(
            {
                "field": field,
                "operation": "Sum" if match.group(1).upper() == "SUM" else "Average",
                "output": alias,
            }
        )

    output_order = params.get("output_order")
    expected_order = [*groups, *[item["output"] for item in mapped]]
    if output_order != expected_order:
        return _pending(
            node_id,
            params,
            evidence,
            "El orden declarado no coincide con la salida de grupos y agregados "
            "de este subconjunto.",
        )

    return DataFlowNode(
        id=node_id,
        kind="Aggregate",
        params={
            "group_by": list(groups),
            "aggregations": mapped,
            "input_types": types,
            "output_order": list(output_order),
            "input_order": list(input_order),
            "source_params": deepcopy(params),
        },
        status="parcial",
        notes=[
            "Falta validar valores missing SAS frente a NULL Qlik, precisión y tipo de salida.",
            "El orden final de campos del procesador debe verificarse en DataFlow.",
        ],
        evidence=list(evidence),
    )


def _count_star_script_node(
    node_id: str,
    params: dict[str, Any],
    evidence: list[Evidence],
    input_order: list[str],
    input_kind: str | None,
    aggregations: object,
) -> DataFlowNode:
    """Emite COUNT(*) escalar o agrupado sobre una fuente directa explícita."""
    if input_kind not in {"read", "read_file"}:
        return _pending(
            node_id,
            params,
            evidence,
            "COUNT(*) con Qlik Script requiere una fuente directa; entradas transformadas "
            "requieren confirmar el nombre de tabla Resident.",
        )
    if params.get("pendiente"):
        return _pending(
            node_id, params, evidence, "El agregado requiere remezcla SAS no soportada."
        )
    if (
        not isinstance(aggregations, list)
        or len(aggregations) != 1
        or not isinstance(aggregations[0], dict)
        or not isinstance(aggregations[0].get("expression"), str)
        or not _COUNT_STAR.fullmatch(aggregations[0]["expression"].strip())
    ):
        return _pending(
            node_id,
            params,
            evidence,
            "Qlik Script solo mapea COUNT(*) como única agregación; agregados mixtos siguen "
            "pendientes.",
        )
    alias = aggregations[0].get("alias")
    groups = params.get("group_by")
    outputs = params.get("group_outputs", [])
    if (
        not isinstance(alias, str)
        or not _SIMPLE_FIELD.fullmatch(alias)
        or not isinstance(groups, list)
        or not all(isinstance(name, str) and _SIMPLE_FIELD.fullmatch(name) for name in groups)
        or len({name.casefold() for name in groups}) != len(groups)
        or not isinstance(outputs, list)
        or len(outputs) != len(groups)
    ):
        return _pending(
            node_id,
            params,
            evidence,
            "COUNT(*) requiere claves de grupo y alias simples, explícitos y únicos.",
        )
    for name, output in zip(groups, outputs, strict=True):
        if (
            not isinstance(output, dict)
            or not isinstance(output.get("expression"), str)
            or output["expression"].casefold() != name.casefold()
            or not isinstance(output.get("alias"), str)
            or output["alias"].casefold() != name.casefold()
        ):
            return _pending(
                node_id,
                params,
                evidence,
                "Qlik Script solo conserva claves de grupo sin renombrar en este subconjunto.",
            )
    if alias.casefold() in {name.casefold() for name in groups}:
        return _pending(node_id, params, evidence, "El alias COUNT(*) duplica una clave de grupo.")
    output_order = params.get("output_order")
    expected_order = [*groups, alias]
    if output_order != expected_order:
        return _pending(
            node_id,
            params,
            evidence,
            "El orden declarado no coincide con las claves y el alias COUNT(*).",
        )

    source_id = input_order[0]
    source_table = f"LOCAL_ONLY_{source_id}"
    output_table = f"LOCAL_ONLY_{node_id}"
    fields = [*(f"    [{name}]" for name in groups), f"    Count(*) as [{alias}]"]
    fields_text = ",\n".join(fields)
    group_fields = ", ".join(f"[{name}]" for name in groups)
    group_by = f"Group By {group_fields};\n" if groups else ""
    script = (
        f"{output_table}:\n"
        "NoConcatenate\n"
        "LOAD\n"
        f"{fields_text}\n"
        f"Resident [{source_table}]\n"
        f"{group_by}"
        f"Drop Table [{source_table}];"
    )
    return DataFlowNode(
        id=node_id,
        kind="Script",
        params={"script": script, "input_order": list(input_order)},
        status="parcial",
        notes=[
            "SAS COUNT(*) cuenta todas las filas; la clave y el alias son explícitos. "
            "Falta validar existencia/tipo de campos, agrupación de missing/NULL y ejecución "
            "en DataFlow.",
            "Script usa Resident sobre la fuente directa, NoConcatenate y elimina la tabla "
            "entrante; requiere validar los nombres de tabla en un flujo Qlik real.",
        ],
        evidence=list(evidence),
    )


def _typed_as(column: Column | None, allowed: set[str]) -> bool:
    return bool(
        column
        and column.source in {"catalog", "file_header", "derived"}
        and column.type
        and column.type.casefold() in allowed
    )


def _pending(
    node_id: str, params: dict[str, Any], evidence: list[Evidence], reason: str
) -> DataFlowNode:
    return DataFlowNode(
        id=node_id,
        kind="Pending:aggregate",
        params=deepcopy(params),
        status="pendiente",
        notes=[reason],
        evidence=list(evidence),
    )
