"""Agregación determinista del inventario CPF."""

from __future__ import annotations

import hashlib
import math
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Iterable

try:
    from tools.inventario_real_saneo import KNOWN_PROCS, _record, normalise_code
except ModuleNotFoundError:
    from inventario_real_saneo import KNOWN_PROCS, _record, normalise_code


def _merge_flat(records: list[dict[str, Any]], key: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for record in records:
        for name, count in record.get(key, {}).items():
            result[name] = result.get(name, 0) + count
    return result


def _merge_nested(records: list[dict[str, Any]], key: str, child: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for record in records:
        for name, count in record.get(key, {}).get(child, {}).items():
            result[name] = result.get(name, 0) + count
    return result


def _percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def _parameter_keys(records: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    kinds = sorted(
        {kind for record in records for kind in record.get("parameter_keys", {})}
    )
    return {
        kind: _merge_flat(
            [{"values": record.get("parameter_keys", {}).get(kind, {})} for record in records],
            "values",
        )
        for kind in kinds
    }


def inventory_cpf_texts(texts: Iterable[str], workers: int = 1) -> dict[str, Any]:
    sources = list(texts)
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            records = list(pool.map(_record, sources, chunksize=8))
    else:
        records = [_record(source) for source in sources]
    valid = [record for record in records if record.get("valido")]
    blocks = [block for record in valid for block in record["blocks"]]
    procs = _merge_flat(valid, "procs")
    known_procs = {name: count for name, count in procs.items() if name in KNOWN_PROCS}
    functions = _merge_nested(valid, "functions", "conocidas")
    return {
        "version": 1,
        "proyectos_leidos": len(valid),
        "json_invalidos": len(records) - len(valid),
        "nodos": {
            "tipos": _merge_flat(valid, "node_types"),
            "claves_parameters": _parameter_keys(valid),
        },
        "bloques": {
            "totales": len(blocks),
            "unicos": len(
                {hashlib.sha1(normalise_code(block).encode()).hexdigest() for block in blocks}
            ),
        },
        "lineas": {
            "totales": sum(record["lines"] for record in valid),
            "p50": _percentile([record["lines"] for record in valid], 0.50),
            "p90": _percentile([record["lines"] for record in valid], 0.90),
            "p99": _percentile([record["lines"] for record in valid], 0.99),
            "max": max((record["lines"] for record in valid), default=0),
        },
        "pasos": {
            "tipos": _merge_flat(valid, "step_types"),
            "procs": {
                **dict(sorted(known_procs.items())),
                "otros": sum(procs.values()) - sum(known_procs.values()),
            },
        },
        "funciones": {
            "conocidas": dict(sorted(functions.items())),
            "otros": sum(record.get("functions", {}).get("otros", 0) for record in valid),
        },
        "construcciones": _merge_flat(valid, "flags"),
        "motores": {
            key: dict(sorted(_merge_nested(valid, "engines", key).items()))
            for key in ("libname", "dbms", "connect_to")
        },
        "formatos": {
            key: dict(sorted(_merge_nested(valid, "formats", key).items()))
            for key in ("put", "input")
        },
        "macros_externas": {
            "distintas": sum(record["macros"]["externas_distintas"] for record in valid),
            "conteos": sorted(
                (count for record in valid for count in record["macros"]["conteos"]),
                reverse=True,
            ),
        },
        "includes": {
            "distintos": sum(record["includes"]["distintos"] for record in valid),
            "conteos": sorted(
                (count for record in valid for count in record["includes"]["conteos"]),
                reverse=True,
            ),
        },
    }
