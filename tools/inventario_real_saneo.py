"""Análisis interno saneado de textos CPF para el inventario real."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

import yaml

from sgm.frontend.lexer import MACRO_KEYWORDS
from sgm.frontend.steps_tipos import Proc
from sgm.ingest.cache_bloques import analizar
from sgm.ingest.cpf import CpfFlow, CpfNode, parse_cpf_json

ROOT = Path(__file__).resolve().parents[1]
CACHE_BLOQUES = ROOT / "out" / ".cache" / "bloques"
_FUNCTION_CATALOGS = (
    ROOT / "rules/sas/catalogo/funciones-guia.yaml",
    ROOT / "rules/sas/catalogo/funciones-usadas.yaml",
)
_PROC_CATALOGS = (
    ROOT / "rules/sas/catalogo/procs-usados.yaml",
    ROOT / "rules/sas/catalogo/procedimientos-migrador.yaml",
)
_CONSTRUCTIONS = {
    "macro_definition": r"%macro\b",
    "macro_let": r"%let\b",
    "macro_sysfunc": r"%sysfunc\s*\(",
    "macro_include": r"%include\b",
    "macro_do": r"%do\b",
    "macro_if": r"%if\b",
    "symput": r"\bcall\s+symputx?\s*\(",
    "sql_into": r"\binto\s*:\w+",
    "impala_passthrough": r"\bconnect\s+to\s+impala\b",
    "execute_by": r"\bexecute\b.*?\bby\s+\w+\b",
    "from_connection": r"\bfrom\s+connection\s+to\b",
    "bulkload": r"\bbulkload\s*=",
    "proc_import": r"\bproc\s+import\b",
    "proc_export": r"\bproc\s+export\b",
    "proc_transpose": r"\bproc\s+transpose\b",
    "monotonic": r"\bmonotonic\s*\(",
    "rsubmit_signon": r"\b(?:rsubmit|signon|endrsubmit|signoff)\b",
    "pipe": r"\bpipe\b",
    "upload_download": r"\bproc\s+(?:upload|download)\b",
    "call_execute": r"\bcall\s+execute\b",
    "email": r"\bemail\b",
    "ods": r"\bods\b",
    "merge": r"\bmerge\b",
    "first_last": r"\b(?:first|last)\.[A-Za-z_]\w*",
    "hash": r"\bdeclare\s+hash\b",
}
_SAFE_ENGINES = frozenset(
    {
        "base",
        "csv",
        "excel",
        "hadoop",
        "impala",
        "meta",
        "mysql",
        "odbc",
        "oracle",
        "postgres",
    }
)
_SAFE_PARAMETER_KEYS = frozenset(
    {
        "action",
        "code",
        "columns",
        "connectors",
        "dataRowOption",
        "dependencies",
        "delimiterOption",
        "fileSheet",
        "fileType",
        "filters",
        "getnamesOption",
        "groups",
        "guessingRowsOption",
        "label",
        "outputName",
        "serializedData",
        "sorts",
    }
)


def _catalog_names(paths: Iterable[Path]) -> tuple[set[str], set[str]]:
    names: set[str] = set()
    routines: set[str] = set()
    for path in paths:
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for entry in document.get("entries", []):
            title = str(entry.get("nombre", "")).strip().upper()
            if title.startswith("CALL "):
                title = title[5:]
                match = re.match(r"[A-Z_]\w*", title)
                if match:
                    routines.add(match.group(0))
            match = re.match(r"[A-Z_]\w*", title)
            if match:
                names.add(match.group(0))
    return names, routines


KNOWN_FUNCTIONS, CALL_ROUTINES = _catalog_names(_FUNCTION_CATALOGS)
KNOWN_PROCS = {
    str(entry.get("id", "")).lower()
    for path in _PROC_CATALOGS
    for entry in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("entries", [])
    if entry.get("id")
}


def normalise_code(text: str) -> str:
    """Quita comentarios y espacios; nunca devuelve el texto original."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"%\*[^;]*;", "", text, flags=re.IGNORECASE)
    text = re.sub(r"(?im)(?:^|;)\s*\*[^;]*;", "", text)
    return " ".join(text.split()).lower()


def _walk_nodes(flow: CpfFlow) -> Iterable[CpfNode]:
    for node in flow.steps:
        yield node
        if node.subflow is not None:
            yield from _walk_nodes(node.subflow)


def _scan_functions(text: str) -> dict[str, Any]:
    found: Counter[str] = Counter()
    other = 0
    call_spans: list[tuple[int, int]] = []
    for match in re.finditer(r"\bcall\s+([A-Za-z_]\w*)", text, re.IGNORECASE):
        name = match.group(1).upper()
        call_spans.append((match.start(1), match.end(1)))
        if name in CALL_ROUTINES:
            found[name] += 1
        else:
            other += 1
    for match in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", text):
        if any(start <= match.start(1) < end for start, end in call_spans):
            continue
        name = match.group(1).upper()
        if name in KNOWN_FUNCTIONS:
            found[name] += 1
        else:
            other += 1
    return {"conocidas": dict(sorted(found.items())), "otros": other}


def _scan_formats(text: str) -> dict[str, dict[str, int]]:
    counts = {"put": Counter(), "input": Counter()}
    pattern = re.compile(
        r"\b(put|input)\s*\([^,;]+,\s*([A-Za-z_$][A-Za-z0-9_$]*\.?\d*)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        kind, raw_format = match.group(1).lower(), match.group(2).upper()
        standard = bool(re.fullmatch(r"\$?\d+(?:\.\d+)?", raw_format)) or raw_format.startswith(
            ("DATE", "DATETIME", "DDMMYY", "JULIAN", "MMDDYY", "MONYY", "TIME", "YY")
        )
        counts[kind]["estandar" if standard else "otros"] += 1
    return {key: dict(value) for key, value in counts.items()}


def _scan_macros(texts: Iterable[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    definitions: set[str] = set()
    calls: Counter[str] = Counter()
    includes: Counter[str] = Counter()
    for text in texts:
        definitions.update(
            name.lower()
            for name in re.findall(r"%macro\s+([A-Za-z_]\w*)", text, re.IGNORECASE)
        )
        for name in re.findall(r"%([A-Za-z_]\w*)", text, re.IGNORECASE):
            if name.lower() not in MACRO_KEYWORDS:
                calls[name.lower()] += 1
        for path in re.findall(r"%include\s+['\"]([^'\"]+)", text, re.IGNORECASE):
            includes[re.sub(r"\s+", " ", path.strip().lower())] += 1
    external = [count for name, count in calls.items() if name not in definitions]
    return (
        {"externas_distintas": len(external), "conteos": sorted(external, reverse=True)},
        {"distintos": len(includes), "conteos": sorted(includes.values(), reverse=True)},
    )


def _record(source: str) -> dict[str, Any]:
    try:
        project = parse_cpf_json(source)
    except (TypeError, ValueError, json.JSONDecodeError):
        return {"valido": False}
    nodes = list(_walk_nodes(project.root))
    blocks = [block.source for block in project.code_blocks() if block.source.strip()]
    node_types = Counter(node.kind for node in nodes)
    parameter_keys: dict[str, Counter[str]] = {}
    for node in nodes:
        parameter_keys.setdefault(node.kind, Counter()).update(
            key if key in _SAFE_PARAMETER_KEYS else "otros" for key in node.parameter_keys
        )
    step_types: Counter[str] = Counter()
    procs: Counter[str] = Counter()
    functions: Counter[str] = Counter()
    function_other = 0
    flags: Counter[str] = Counter()
    engines: dict[str, Counter[str]] = {
        "libname": Counter(),
        "dbms": Counter(),
        "connect_to": Counter(),
    }
    formats: dict[str, Counter[str]] = {"put": Counter(), "input": Counter()}
    for block in blocks:
        flags.update(
            name
            for name, pattern in _CONSTRUCTIONS.items()
            for _ in re.finditer(pattern, block, re.IGNORECASE | re.DOTALL)
        )
        for match in re.finditer(r"\blibname\s+\w+\s+([A-Za-z_]\w*)", block, re.IGNORECASE):
            value = match.group(1).lower()
            engines["libname"][value if value in _SAFE_ENGINES else "otros"] += 1
        for key, regex in (
            ("dbms", r"\bdbms\s*=\s*([A-Za-z_]\w*)"),
            ("connect_to", r"\bconnect\s+to\s+([A-Za-z_]\w*)"),
        ):
            for match in re.finditer(regex, block, re.IGNORECASE):
                value = match.group(1).lower()
                engines[key][value if value in _SAFE_ENGINES else "otros"] += 1
        scanned = _scan_functions(block)
        functions.update(scanned["conocidas"])
        function_other += scanned["otros"]
        scanned_formats = _scan_formats(block)
        for key in formats:
            formats[key].update(scanned_formats[key])
        parsed = analizar(block, CACHE_BLOQUES)
        for step in parsed:
            step_types[type(step).__name__] += 1
            if isinstance(step, Proc):
                procs[step.name.lower()] += 1
            elif type(step).__name__ == "ProcSql":
                procs["sql"] += 1
    macro_external, includes = _scan_macros(blocks)
    return {
        "valido": True,
        "node_types": dict(node_types),
        "parameter_keys": {
            kind: dict(sorted(values.items())) for kind, values in parameter_keys.items()
        },
        "blocks": blocks,
        "lines": sum(len(block.splitlines()) for block in blocks),
        "step_types": dict(step_types),
        "procs": dict(procs),
        "functions": {"conocidas": dict(functions), "otros": function_other},
        "flags": dict(flags),
        "engines": {key: dict(value) for key, value in engines.items()},
        "formats": formats,
        "macros": macro_external,
        "includes": includes,
    }
