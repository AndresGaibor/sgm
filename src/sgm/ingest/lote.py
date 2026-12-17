"""Traducción por lotes de proyectos CPF y programas SAS a `.dfw` locales con informe.

Las entradas pueden ser archivos `.cpf`/`.sas`, carpetas y `.zip` que los contengan. El lote se
reparte entre procesos; cada proyecto se traduce aislado, así que un fallo no detiene a los demás.
La salida lleva rutas y etiquetas del cliente: va a una carpeta local, nunca al repositorio.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sgm.qlik.dataflow.project import ProjectResult, translate_cpf_text, translate_program

SUFFIXES = {".cpf", ".sas"}


@dataclass(frozen=True)
class Entry:
    """Un proyecto por traducir: un archivo, o un miembro de un zip."""

    name: str
    path: str
    member: str | None = None
    texto: str | None = None  # contenido ya leído (pruebas y entradas en memoria)

    def read(self) -> str:
        if self.texto is not None:
            return self.texto
        if self.member is None:
            raw = Path(self.path).read_bytes()
        else:
            with zipfile.ZipFile(self.path) as archive:
                raw = archive.read(self.member)
        return raw.decode("utf-8-sig", errors="replace")


def discover(inputs: list[Path]) -> list[Entry]:
    """Lista los proyectos de las entradas, en orden estable."""
    entries: list[Entry] = []
    for source in inputs:
        if source.is_file() and source.suffix.lower() == ".zip":
            with zipfile.ZipFile(source) as archive:
                for info in sorted(archive.infolist(), key=lambda item: item.filename):
                    if Path(info.filename).suffix.lower() in SUFFIXES and not info.is_dir():
                        name = f"{source.stem}/{info.filename}"
                        entries.append(Entry(name, str(source), info.filename))
        elif source.is_file():
            entries.append(Entry(source.name, str(source)))
        elif source.is_dir():
            for candidate in sorted(source.rglob("*")):
                if candidate.is_file() and candidate.suffix.lower() in SUFFIXES:
                    name = f"{source.name}/{candidate.relative_to(source).as_posix()}"
                    entries.append(Entry(name, str(candidate)))
    return entries


def safe_dir(name: str) -> str:
    """Nombre de carpeta corto y estable para un proyecto (evita rutas largas en Windows)."""
    stem = re.sub(r"[^\w.-]+", "_", Path(name).with_suffix("").as_posix())[-80:].strip("._")
    return f"{stem}-{hashlib.sha1(name.encode()).hexdigest()[:8]}"


def _translate(entry: Entry, external_files: dict[str, str] | None = None) -> ProjectResult:
    try:
        text = entry.read()
    except (OSError, zipfile.BadZipFile) as error:
        return ProjectResult(entry.name, "ilegible", error=f"{type(error).__name__}: {error}"[:300])
    if Path(entry.name).suffix.lower() == ".sas":
        return translate_program(entry.name, text, [(1, "archivo")], "sas", external_files)
    return translate_cpf_text(entry.name, text, external_files)


def _run(task: tuple[Entry, str | None, dict[str, str] | None]) -> dict[str, Any]:
    entry, out_dir, external_files = task
    result = _translate(entry, external_files)
    folder = safe_dir(entry.name)
    components = []
    for component in result.components:
        record: dict[str, Any] = {
            "indice": component.index,
            "nodos": component.kinds,
            "datos": component.data,
            "bloque": component.block,
            "lineas": [component.line_start, component.line_end],
            "motivo": component.reason,
            "dfw": None,
        }
        if component.document is not None and out_dir is not None:
            target = Path(out_dir) / folder
            target.mkdir(parents=True, exist_ok=True)
            file = target / f"componente-{component.index:04d}.dfw"
            file.write_text(
                json.dumps(component.document, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            record["dfw"] = f"{folder}/{file.name}"
        elif component.document is not None:
            record["dfw"] = "(sin escribir)"
        components.append(record)
    return {
        "proyecto": entry.name,
        "origen": result.origin,
        "bloques": result.blocks,
        "lineas": result.lines,
        "huecos": result.gaps,
        "error": result.error,
        "componentes": components,
        "pendientes": dict(result.pending_kinds),
        "requiere_script": result.requiere_script,
        "requisitos_externos": result.external_requirements,
        "macros_sin_definicion": result.unresolved_macros,
    }


def translate_all(
    entries: list[Entry], out_dir: Path | None, workers: int = 1,
    external_files: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Traduce todos los proyectos; con `workers > 1` los reparte entre procesos."""
    tasks = [(entry, str(out_dir) if out_dir else None, external_files) for entry in entries]
    if workers <= 1:
        return [_run(task) for task in tasks]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_run, tasks, chunksize=4))


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Cifras globales. Se cuentan componentes conexos con datos (Source, Target o aristas);
    las sentencias de control sueltas (`%let`, `OPTIONS`, `PUT`...) se cuentan aparte porque no
    mueven datos y no tienen procesador DataFlow."""
    states: Counter[str] = Counter()
    control: Counter[str] = Counter()
    pending: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    data_total = data_done = 0
    for item in results:
        if item["error"]:
            states["con_error"] += 1
            errors[re.sub(r"\d+", "N", item["error"])[:100]] += 1
            continue
        data = [c for c in item["componentes"] if c["datos"]]
        for component in item["componentes"]:
            if not component["datos"]:
                control.update(component["nodos"])
        done = sum(1 for c in data if c["dfw"])
        data_total += len(data)
        data_done += done
        blocked = bool(
            item.get("requiere_script") or item.get("requisitos_externos")
            or item.get("macros_sin_definicion")
        )
        if blocked:
            states["requiere_revision"] += 1
        elif not data:
            states["sin_datos"] += 1
        elif done == len(data) and not blocked:
            states["completo"] += 1
        elif done:
            states["parcial"] += 1
        else:
            states["sin_dfw"] += 1
        for component in data:
            for kind, count in component["nodos"].items():
                if kind.startswith("Pending:"):
                    pending[kind] += count
            if component["motivo"]:
                reasons[re.sub(r"op\d+|w\d+", "<nodo>", component["motivo"])[:110]] += 1
    return {
        "proyectos": len(results),
        "estados": dict(states),
        "componentes_con_datos": data_total,
        "componentes_con_dfw": data_done,
        "control_sin_datos": control.most_common(10),
        "errores": errors.most_common(10),
        "pendientes_por_tipo": pending.most_common(25),
        "motivos_de_rechazo": reasons.most_common(25),
    }


def write_report(results: list[dict[str, Any]], out_dir: Path) -> Path:
    """Escribe `informe.json` (por proyecto) y `resumen.md` (cifras globales)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "informe.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    summary = summarize(results)
    lines = [
        "# Resumen de la traducción por lotes",
        "",
        f"- Proyectos: {summary['proyectos']}",
        f"- Estados: {summary['estados']}",
        f"- Componentes con datos: {summary['componentes_con_datos']}; "
        f"con `.dfw`: {summary['componentes_con_dfw']}",
        "",
        "## Errores de lectura o compilación",
        *[f"- {count} × {text}" for text, count in summary["errores"]],
        "",
        "## Sentencias de control sueltas (sin datos)",
        *[f"- {count} × {kind}" for kind, count in summary["control_sin_datos"]],
        "",
        "## Nodos pendientes por tipo (componentes con datos)",
        *[f"- {count} × {kind}" for kind, count in summary["pendientes_por_tipo"]],
        "",
        "## Motivos de rechazo al serializar",
        *[f"- {count} × {text}" for text, count in summary["motivos_de_rechazo"]],
        "",
        "Un `.dfw` es estructural y local: no se importó ni se ejecutó en Qlik.",
        "",
    ]
    report = out_dir / "resumen.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    return report
