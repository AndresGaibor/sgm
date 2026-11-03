"""Utilidades de la CLI: lectura de los programas SAS, carga de `env/` y escritura de la salida."""

import json
from pathlib import Path

import typer

from sgm.catalog.config import ConfigError, Env, load_env
from sgm.emit.guide_md import render_guide
from sgm.emit.plan_json import plan_to_dict
from sgm.ingest.importer import looks_like_sas


def _collect(path: Path) -> dict[str, str]:
    """Textos de los programas SAS: un archivo, o todos los de una carpeta (rutas relativas)."""
    if path.is_file():
        return {path.name: path.read_text(encoding="utf-8", errors="replace")}
    files: dict[str, str] = {}
    for candidate in sorted(path.rglob("*")):
        if not candidate.is_file() or candidate.suffix.lower() not in {".sas", ".txt"}:
            continue
        text = candidate.read_text(encoding="utf-8", errors="replace")
        if candidate.suffix.lower() == ".sas" or looks_like_sas(text):
            files[candidate.relative_to(path).as_posix()] = text
    return files


def _env() -> Env:
    """`env/` cargado y validado. Un archivo mal formado detiene el comando con su mensaje."""
    try:
        return load_env()
    except ConfigError as error:
        typer.echo(f"Configuración no válida: {error}", err=True)
        raise typer.Exit(code=2) from error


def _project_name(source: Path) -> str:
    return source.stem if source.is_file() else source.name


def _write_outputs(out: Path, compiled: dict) -> list[str]:
    """Escribe guía y plan de cada programa. Devuelve los nombres escritos."""
    names: list[str] = []
    for program, result in compiled.items():
        stem = Path(program).with_suffix("").as_posix().replace("/", "__")
        guide = f"{stem}.guide.md"
        plan = f"{stem}.plan.json"
        (out / guide).write_text(render_guide(result.plan), encoding="utf-8")
        payload = plan_to_dict(result.plan)
        (out / plan).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        names += [guide, plan]
    return names
