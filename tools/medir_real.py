"""Mide conservación y estado de traducción por proyecto sin publicar nombres de cliente."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import impacto_huellas  # noqa: E402

from sgm.cli_migrar import migrar  # noqa: E402
from sgm.frontend.lexer import split_statements  # noqa: E402
from sgm.frontend.steps import parse_steps  # noqa: E402
from sgm.ingest.cpf_programa import program_from_cpf  # noqa: E402
from sgm.ingest.familias import agrupar  # noqa: E402
from sgm.ingest.lote import Entry, discover  # noqa: E402
from sgm.qlik.dataflow.project import translate_cpf_text, translate_program  # noqa: E402

DESTINOS = ("talend", "qlik-script", "qlik-dataflow", "qlik-mixto")
_EXTERNOS: dict[str, str] | None = None  # biblioteca de macros del cliente (--externos)

def _weight(step: object) -> int:
    line = getattr(step, "line", None)
    end = getattr(step, "end_line", line)
    if not isinstance(line, int) or not isinstance(end, int):
        return 1
    return max(1, end - line + 1)


def _steps(text: str) -> list[object]:
    source, _, _ = program_from_cpf(text)
    parsed, _ = parse_steps(split_statements(source))
    return parsed


def _code_from_component(component: Any) -> str:
    if component.reason:
        raw = component.reason
    else:
        raw = next(
            (kind for kind in component.kinds if kind.lower().startswith("pending:")),
            "sin-equivalencia",
        )
    safe = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    return f"P-QDF-{safe.upper() or 'SIN-EQUIVALENCIA'}"


def _error_type(value: object) -> str:
    if isinstance(value, str):
        match = re.match(r"([A-Za-z_]\w*):", value)
        if match:
            return match.group(1)
    return type(value).__name__


def _qlik_state(result: Any, step: object) -> tuple[str, str | None]:
    start = getattr(step, "line", 1)
    end = getattr(step, "end_line", start)
    components = [
        component
        for component in result.components
        if component.line_start is not None
        and component.line_end is not None
        and component.line_start <= end
        and component.line_end >= start
    ]
    if not components:
        return (
            ("traducido", None)
            if result.error is None
            else ("error", _error_type(result.error))
        )
    states: list[tuple[str, str | None]] = []
    for component in components:
        has_pending = bool(component.reason) or any(
            kind.lower().startswith("pending:") for kind in component.kinds
        )
        if component.document is None:
            states.append(("pendiente", _code_from_component(component)))
        elif has_pending:
            states.append(("parcial", None))
        else:
            states.append(("traducido", None))
    if any(state == "parcial" for state, _ in states):
        return "parcial", None
    pending = next((code for state, code in states if state == "pendiente"), None)
    if pending is not None:
        return (
            ("parcial", None)
            if any(state == "traducido" for state, _ in states)
            else ("pendiente", pending)
        )
    return "traducido", None


def _talend_states(result: Any, steps: list[object]) -> list[tuple[str, str | None]]:
    pending = [(item.linea, item.codigo) for item in result.pendientes]
    traced = {line for lines in result.traza.values() for line in lines}
    states: list[tuple[str, str | None]] = []
    for step in steps:
        start = getattr(step, "line", 1)
        end = getattr(step, "end_line", start)
        pending_codes = [
            code for line, code in pending if line is None or start <= line <= end
        ]
        has_trace = any(start <= line <= end for line in traced)
        if pending_codes and has_trace:
            states.append(("parcial", None))
        elif pending_codes:
            states.append(("pendiente", pending_codes[0]))
        elif has_trace or not result.pendientes:
            states.append(("traducido", None))
        else:
            states.append(("pendiente", pending[0][1]))
    return states


def _script_states(programa: Any, steps: list[object]) -> list[tuple[str, str | None]]:
    """Estado de cada paso SAS según las sentencias Qlik que lo citan por su evidencia."""
    emitidas = [s for s in programa.sentencias() if s.evidencia is not None and s.texto.strip()]
    estados: list[tuple[str, str | None]] = []
    for step in steps:
        inicio = getattr(step, "line", 1)
        fin = getattr(step, "end_line", inicio)
        citan = [
            s for s in emitidas
            if s.evidencia.line_start <= fin and s.evidencia.line_end >= inicio
        ]
        pendientes = [s for s in citan if s.estado == "pendiente"]
        resueltas = [s for s in citan if s.estado != "pendiente"]
        if pendientes and not resueltas:
            estados.append(("pendiente", pendientes[0].codigo))
        elif pendientes or any(s.estado == "parcial" for s in citan):
            estados.append(("parcial", None))
        else:
            estados.append(("traducido", None))
    return estados


def _lineas_dataflow(plan: Any, aceptados: list[Any], steps: list[object]) -> int:
    """Líneas ponderadas de los pasos SAS que cubren los tramos que van a DataFlow."""
    rangos = [
        (ev.line_start, ev.line_end)
        for tramo in aceptados
        for op_id in tramo.operadores
        for ev in plan.graph.operator(op_id).evidence
    ]
    total = 0
    for step in steps:
        inicio = getattr(step, "line", 1)
        fin = getattr(step, "end_line", inicio)
        if any(a <= fin and b >= inicio for a, b in rangos):
            total += _weight(step)
    return total


def _project_metric(text: str, destino: str, name: str) -> dict[str, Any]:
    extra: dict[str, int] = (
        {"dataflow": 0, "tramos": 0, "procesadores_max": 0} if destino == "qlik-mixto" else {}
    )
    try:
        steps = _steps(text)
        if destino == "qlik-dataflow":
            result = (
                translate_cpf_text(name, text)
                if text.lstrip().startswith("{")
                else translate_program(name, text, [(1, "archivo")], "sas")
            )
            states = [_qlik_state(result, step) for step in steps]
            if result.error is not None and result.origin == "invalido":
                # El CPF no cumple el formato: no hay traducción posible (no es un fallo).
                states = [("pendiente", "P-QDF-ENTRADA-INVALIDA") for _ in steps]
            elif result.error is not None:
                states = [("error", _error_type(result.error)) for _ in steps]
        elif destino == "qlik-script":
            from sgm.qlik.script.migrar import compilar_script

            source, _, _ = program_from_cpf(text)
            programa, _, _ = compilar_script(source, "programa", _EXTERNOS)
            states = _script_states(programa, steps)
        elif destino == "qlik-mixto":
            from sgm.qlik.mixto import compilar_mixto

            source, _, _ = program_from_cpf(text)
            plan, programa, aceptados, _, _ = compilar_mixto(
                source, "programa", externos=_EXTERNOS)
            states = _script_states(programa, steps)
            extra = {
                "dataflow": _lineas_dataflow(plan, aceptados, steps),
                "tramos": len(aceptados),
                "procesadores_max": max((t.procesadores for t in aceptados), default=0),
            }
        else:
            source, _, _ = program_from_cpf(text)
            with tempfile.TemporaryDirectory(prefix="sgm-medida-") as folder:
                source_path = Path(folder) / "programa.sas"
                source_path.write_text(source, encoding="utf-8")
                result = migrar(source_path, Path(folder) / "out")
            states = _talend_states(result, steps)
    except ValueError as error:  # un CPF que no es JSON válido no tiene pasos que contar
        if "JSON" in str(error):
            return {"proyecto": hashlib.sha1(name.encode("utf-8")).hexdigest()[:16], "origen": 0,
                    "traducido": 0, "parcial": 0, "pendiente": 0, "pendiente_codigos": {},
                    "errores": {}, "conservacion": True, "ilegible": True}
        steps, states, error_type = [], [], "ValueError"
    except Exception as error:  # la métrica informa el fallo, no detiene el lote
        steps = []
        states = []
        error_type = type(error).__name__
        if destino == "qlik-mixto":
            extra = {"dataflow": 0, "tramos": 0, "procesadores_max": 0}
    else:
        error_type = None

    counts = {"traducido": 0, "parcial": 0, "pendiente": 0}
    pending_codes: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    origin = 0
    for step, (state, code) in zip(steps, states, strict=False):
        weight = _weight(step)
        origin += weight
        if state == "error":
            errors[code or "Error"] += weight
        else:
            counts[state] += weight
            if state == "pendiente" and code:
                pending_codes[code] += weight
    if error_type:
        errors[error_type] += 1
    conserved = not errors and origin == sum(counts.values())
    if not conserved and origin:
        errors["conservacion"] += abs(origin - sum(counts.values())) or 1
    return {
        "proyecto": hashlib.sha1(name.encode("utf-8")).hexdigest()[:16],
        "origen": origin,
        **counts,
        "pendiente_codigos": dict(sorted(pending_codes.items())),
        "errores": dict(sorted(errors.items())),
        "conservacion": conserved,
        **extra,
    }


def medir_textos(texts: list[str], destino: str) -> dict[str, Any]:
    if destino not in DESTINOS:
        raise ValueError(f"destino no soportado: {destino}")
    details = [
        _project_metric(text, destino, f"texto-{index}")
        for index, text in enumerate(texts)
    ]
    return _aggregate(details, destino, 0)


ENTRADAS = {
    "talend": ("sgm.cli_migrar",),
    "qlik-script": ("sgm.qlik.script.migrar",),
    "qlik-dataflow": ("sgm.qlik.dataflow.project",),
    "qlik-mixto": ("sgm.qlik.mixto",),
}
COMUNES = ("sgm.ingest.cpf_programa", "sgm.frontend.steps", "sgm.frontend.lexer")
_CACHE: tuple[str, str] | None = None


def _huella_destino(destino: str) -> str:
    """Huella del código que decide la medida de un destino (y de este archivo)."""
    grafo = impacto_huellas.Grafo.construir(REPO, impacto_huellas.CACHE_IMPACTO)
    codigo = grafo.huella_de(ENTRADAS[destino] + COMUNES)
    propio = Path(__file__).read_bytes()
    return hashlib.sha256(codigo.encode() + propio).hexdigest()


def _iniciar(
    externos: dict[str, str] | None, cache: tuple[str, str] | None = None
) -> None:
    global _EXTERNOS, _CACHE
    _EXTERNOS = externos
    _CACHE = cache


def _ruta_cache(task: tuple[str, str, str]) -> Path | None:
    if _CACHE is None:
        return None
    carpeta, digest_externos = _CACHE
    text, destino, name = task
    clave = hashlib.sha256(
        "\0".join((digest_externos, destino, name, text)).encode("utf-8", "replace")
    ).hexdigest()
    return Path(carpeta) / clave[:2] / f"{clave}.json"


def _measure_task(task: tuple[str, str, str]) -> dict[str, Any]:
    if _CACHE is None:
        return _project_metric(*task)
    archivo = _ruta_cache(task)
    assert archivo is not None
    try:
        return json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pass
    medida = _project_metric(*task)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    temporal = archivo.with_name(f"{archivo.name}.{os.getpid()}.tmp")
    temporal.write_text(json.dumps(medida, ensure_ascii=False), encoding="utf-8")
    temporal.replace(archivo)
    return medida


def _aggregate(details: list[dict[str, Any]], destino: str, omitidas: int) -> dict[str, Any]:
    totals = Counter()
    pending = Counter()
    errors = Counter()
    for item in details:
        for key in ("origen", "traducido", "parcial", "pendiente"):
            totals[key] += item[key]
        pending.update(item["pendiente_codigos"])
        errors.update(item["errores"])
    if destino == "qlik-mixto":
        totals["dataflow"] = sum(item.get("dataflow", 0) for item in details)
        totals["tramos"] = sum(item.get("tramos", 0) for item in details)
        totals["procesadores_max"] = max(
            (item.get("procesadores_max", 0) for item in details), default=0)
    return {
        "version": 1,
        "destino": destino,
        "proyectos": len(details),
        "ilegibles": sum(1 for item in details if item.get("ilegible")),
        "familias_omitidas": omitidas,
        "totales": dict(totals),
        "pendientes": dict(sorted(pending.items())),
        "errores": dict(sorted(errors.items())),
        "errores_conservacion": sum(
            1 for item in details if not item["conservacion"]
        ),
        "proyectos_detalle": details,
    }


def _select_entries(entries: list[Entry], familias: str) -> tuple[list[Entry], int]:
    if familias == "todas":
        return entries, 0
    selected = [familia.ultima for familia in agrupar(entries)]
    return selected, len(entries) - len(selected)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--destino", choices=DESTINOS, required=True)
    parser.add_argument("--salida", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--familias", choices=("ultimas", "todas"), default="ultimas")
    parser.add_argument("--externos", type=Path, help="carpeta con la biblioteca de macros (.sas)")
    parser.add_argument(
        "--cache-dir", type=Path, default=REPO / "out" / ".cache" / "medir_real",
        help="carpeta de la caché de medidas por proyecto",
    )
    parser.add_argument("--muestra", type=int, default=1,
                        help="mide un proyecto de cada N (1 = todos)")
    parser.add_argument("--sin-cache", action="store_true", help="ignora la caché de medidas")
    args = parser.parse_args(argv)
    externos = (
        {f"externo/{p.name}": p.read_text(encoding="utf-8", errors="replace")
         for p in sorted(args.externos.rglob("*.sas"))}
        if args.externos else None
    )
    digest_externos = (
        hashlib.sha256(
            "\n".join(f"{n}:{t}" for n, t in sorted(externos.items())).encode()
        ).hexdigest()
        if externos else ""
    )
    run_cache = None
    if not args.sin_cache:
        entradas = []
        for entrada in args.inputs:
            stat = entrada.stat()
            entradas.append(f"{entrada.resolve()}:{stat.st_size}:{stat.st_mtime_ns}")
        run_key = hashlib.sha256(
            "\n".join(
                [
                    "medir-real-aggregate-v2", _huella_destino(args.destino), digest_externos,
                    args.destino,
                    args.familias, f"muestra={args.muestra}", *sorted(entradas),
                ]
            ).encode()
        ).hexdigest()
        run_cache = args.cache_dir / "_runs" / f"{run_key}.json"
        try:
            resultado = json.loads(run_cache.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
        else:
            args.salida.parent.mkdir(parents=True, exist_ok=True)
            args.salida.write_text(
                json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            return 0
    cache = None
    if not args.sin_cache:
        huella = _huella_destino(args.destino)
        base = args.cache_dir / args.destino
        if base.is_dir():
            for vieja in base.iterdir():
                if vieja.name != huella[:16]:
                    shutil.rmtree(vieja, ignore_errors=True)
        cache = (str(base / huella[:16]), digest_externos)
    _iniciar(externos, cache)
    entries, omitidas = _select_entries(discover(args.inputs), args.familias)
    entries = entries[::args.muestra]
    # Leer cada entrada una vez: para ZIPs evita abrir y descomprimir el mismo archivo
    # repetidamente en el proceso principal y luego en cada worker.
    entries = [
        Entry(entry.name, entry.path, entry.member, entry.read())
        for entry in entries
    ]
    texts = [entry.texto or "" for entry in entries]
    tasks = [(text, args.destino, entry.name) for text, entry in zip(texts, entries, strict=True)]
    cache_completa = cache is not None and all(_ruta_cache(task).is_file() for task in tasks)
    if cache_completa:
        details = [_measure_task(task) for task in tasks]
    elif args.workers > 1:
        with ProcessPoolExecutor(
            max_workers=args.workers, initializer=_iniciar, initargs=(externos, cache)
        ) as pool:
            details = list(pool.map(_measure_task, tasks, chunksize=4))
    else:
        details = [_measure_task(task) for task in tasks]
    result = _aggregate(details, args.destino, omitidas)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    salida_json = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    args.salida.write_text(salida_json, encoding="utf-8")
    if run_cache is not None:
        run_cache.parent.mkdir(parents=True, exist_ok=True)
        temporal = run_cache.with_name(f"{run_cache.name}.{os.getpid()}.tmp")
        temporal.write_text(salida_json, encoding="utf-8")
        temporal.replace(run_cache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
