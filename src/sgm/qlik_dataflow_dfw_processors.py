"""Mapeos de configuraciones de procesadores al sobre local `.dfw`."""

from __future__ import annotations

import re
from typing import Any

from sgm.qlik_dataflow_dfw_filter import filter_component
from sgm.qlik_dataflow_models import DataFlowNode

_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _require(condition: bool, node: DataFlowNode, detail: str) -> None:
    if not condition:
        raise ValueError(f"Nodo {node.id} ({node.kind}): {detail}")


def component_for_node(node: DataFlowNode) -> tuple[str, dict[str, Any]]:
    params = node.params
    if node.kind == "Fork":
        available = ["DEFAULT", *[f"OPTIONAL_{index}" for index in range(1, 10)]]
        ports = params.get("output_ports")
        _require(
            isinstance(ports, list)
            and 1 <= len(ports) <= len(available)
            and ports == available[: len(ports)],
            node,
            "Fork requiere puertos DEFAULT/OPTIONAL consecutivos, hasta diez salidas.",
        )
        return "fork", {}
    if node.kind == "Remove fields":
        names = params.get("names")
        _require(
            isinstance(names, list)
            and bool(names)
            and all(isinstance(name, str) and _FIELD.fullmatch(name) for name in names)
            and len({name.casefold() for name in names}) == len(names),
            node,
            "Remove fields requiere nombres simples y únicos.",
        )
        return "field-remover", {
            "selectors": [
                {"$path_name": name, "path": name, "selected": True} for name in names
            ],
            "$state": "CONFIGURED",
        }
    if node.kind == "Select fields":
        mode, names = params.get("mode"), params.get("names")
        _require(
            mode == "keep" and isinstance(names, list) and bool(names),
            node,
            "Select fields requiere una lista keep explícita.",
        )
        _require(
            all(isinstance(name, str) and _FIELD.fullmatch(name) for name in names),
            node,
            "los campos deben ser identificadores simples.",
        )
        pairs = params.get("pairs", [])
        _require(
            not params.get("distinct") or len(names) > 0,
            node,
            "DISTINCT requiere columnas explícitas.",
        )
        _require(
            isinstance(pairs, list)
            and all(
                isinstance(pair, (list, tuple))
                and len(pair) == 2
                and all(isinstance(name, str) and _FIELD.fullmatch(name) for name in pair)
                for pair in pairs
            ),
            node,
            "RENAME requiere pares de identificadores simples.",
        )
        rename = {pair[0].casefold(): pair[1] for pair in pairs}
        _require(
            len(rename) == len(pairs)
            and set(rename) <= {name.casefold() for name in names}
            and len({rename.get(name.casefold(), name).casefold() for name in names}) == len(names),
            node,
            "RENAME tiene orígenes ausentes o destinos repetidos.",
        )
        selectors = [
            {
                "path": name,
                "field": name,
                "output": rename.get(name.casefold(), ""),
                "selected": True,
            }
            for name in names
        ]
        return "field-selector", {
            "selectors": selectors,
            "distinct": params.get("distinct", False),
            "$state": "CONFIGURED",
        }
    if node.kind == "Filter":
        return filter_component(node)
    if node.kind == "Calculate fields":
        fields = params.get("fields")
        _require(
            isinstance(fields, list) and bool(fields),
            node,
            "Calculate fields requiere campos explícitos.",
        )
        _require(
            all(
                isinstance(item, dict)
                and isinstance(item.get("name"), str)
                and _FIELD.fullmatch(item["name"])
                and isinstance(item.get("expression"), str)
                and item["expression"].strip()
                for item in fields
            ),
            node,
            "cada cálculo requiere nombre simple y expresión no vacía.",
        )
        return "calculate-fields", {
            "calculateFields": [
                {
                    "newColumnName": item["name"],
                    "expressionStatement": item["expression"],
                    "anchorColumn": "",
                    "rightOfAnchor": False,
                    "fieldReferences": [],
                }
                for item in fields
            ],
            "$state": "CONFIGURED",
        }
    if node.kind == "Sort":
        fields = params.get("fields")
        _require(
            isinstance(fields, list) and bool(fields), node, "Sort requiere claves explícitas."
        )
        _require(
            all(
                isinstance(item, dict)
                and isinstance(item.get("name"), str)
                and _FIELD.fullmatch(item["name"])
                and item.get("order") in {"ascending", "descending"}
                for item in fields
            ),
            node,
            "Sort requiere campos y direcciones explícitas.",
        )
        return "sort", {
            "sortFields": [
                {"fieldPath": item["name"], "sortOrder": item["order"].upper()}
                for item in fields
            ],
            "$state": "CONFIGURED",
        }
    if node.kind == "Join":
        join = {
            "inner": "INNER_JOIN",
            "left": "LEFT_OUTER_JOIN",
            "right": "RIGHT_OUTER_JOIN",
            "full": "FULL_OUTER_JOIN",
        }.get(params.get("join_type"))
        conditions = params.get("conditions")
        _require(
            join is not None and isinstance(conditions, list) and bool(conditions),
            node,
            "Join requiere tipo y condiciones explícitas.",
        )
        _require(
            all(
                isinstance(item, dict)
                and _FIELD.fullmatch(str(item.get("left_key", "")))
                and _FIELD.fullmatch(str(item.get("right_key", "")))
                for item in conditions
            ),
            node,
            "Join solo admite llaves simples.",
        )
        return "join", {
            "joinFunction": join,
            "conditions": [
                {
                    "leftKey": item["left_key"],
                    "rightKey": item["right_key"],
                    # Observed in every supplied export; output key semantics remain partial.
                    "keepBothKeysInOutput": False,
                }
                for item in conditions
            ],
            "$state": "CONFIGURED",
        }
    if node.kind == "Union":
        _require(
            isinstance(params.get("union_all"), bool), node, "Union requiere union_all explícito."
        )
        return "union", {"unionAll": params["union_all"], "$state": "CONFIGURED"}
    if node.kind == "Aggregate":
        group_by, operations = params.get("group_by"), params.get("aggregations")
        _require(
            isinstance(group_by, list)
            and bool(group_by)
            and isinstance(operations, list)
            and bool(operations),
            node,
            "Aggregate requiere grupos y operaciones explícitos.",
        )
        _require(
            all(isinstance(name, str) and _FIELD.fullmatch(name) for name in group_by),
            node,
            "Aggregate requiere claves simples.",
        )
        _require(
            all(
                isinstance(item, dict)
                and item.get("operation") in {"Sum", "Average", "Minimum", "Maximum"}
                and isinstance(item.get("field"), str)
                and _FIELD.fullmatch(item["field"])
                and isinstance(item.get("output"), str)
                and _FIELD.fullmatch(item["output"])
                for item in operations
            ),
            node,
            "Aggregate tiene una operación no representable.",
        )
        operation_names = {
            "Sum": "SUM",
            "Average": "AVG",
            "Minimum": "MIN",
            "Maximum": "MAX",
        }
        return "aggregate", {
            "groupBy": [{"fieldPath": field} for field in group_by],
            "operations": [
                {
                    "operation": operation_names[item["operation"]],
                    "fieldPaths": [item["field"]],
                    "outputFieldPath": item["output"],
                }
                for item in operations
            ],
            "$state": "CONFIGURED",
        }
    if node.kind == "Script":
        script = params.get("script")
        _require(
            isinstance(script, str) and bool(script.strip()),
            node,
            "Script requiere código Qlik no vacío.",
        )
        return "script", {"script": script, "$state": "CONFIGURED"}
    raise ValueError(f"Nodo {node.id} ({node.kind}): procesador no representable en `.dfw` local.")
