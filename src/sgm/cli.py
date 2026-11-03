"""CLI de sgm.

Los comandos están agrupados en módulos `cli_*`; aquí se registran en la aplicación principal `app`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Annotated

import typer

from sgm import cache, trinquete
from sgm import diagnostics as diagnostics_mod
from sgm import explain as explain_mod
from sgm import intake as intake_mod
from sgm import lineage as lineage_mod
from sgm import metrics as metrics_mod
from sgm.batch import compile_batch
from sgm.cli_decisions import decisions_app
from sgm.cli_env import env_app
from sgm.cli_gaps import gaps_app
from sgm.cli_rules import case_app, rules_app
from sgm.cli_support import _collect, _env, _project_name, _write_outputs
from sgm.ingest.importer import ImportError_
from sgm.store import gaps as gap_store
from sgm.store import overrides as override_store
from sgm.store.db import Store

app = typer.Typer(
    help="sgm: compila programas SAS a guías de migración Talend.", no_args_is_help=True
)
app.add_typer(decisions_app, name="decisions")
app.add_typer(gaps_app, name="gaps")
app.add_typer(rules_app, name="rules")
app.add_typer(case_app, name="case")
app.add_typer(env_app, name="env")


@app.callback()
def main() -> None:
    """Punto de entrada: cada subcomando es una operación de sgm."""


@app.command()
def compile(
    source: Annotated[Path, typer.Argument(help="Archivo .sas o carpeta con programas.")],
    out: Annotated[Path, typer.Option("--out", help="Carpeta de salida.")] = Path("out"),
    workers: Annotated[int, typer.Option("--workers", help="Programas en paralelo.")] = 1,
    no_cache: Annotated[bool, typer.Option("--no-cache", help="No usar la caché.")] = False,
) -> None:
    """Escribe `<programa>.guide.md` y `<programa>.plan.json` por cada programa."""
    if not source.exists():
        raise typer.BadParameter(f"no existe: {source}")
    files = _collect(source)
    if not files:
        typer.echo("No hay programas SAS en la fuente.")
        raise typer.Exit(code=1)
    out.mkdir(parents=True, exist_ok=True)
    key = cache.project_key(files)
    if not no_cache:
        restored = cache.restore(out, key)
        if restored:
            typer.echo(f"Caché: {len(restored)} archivos recuperados sin recalcular.")
            return
    compiled, _ = compile_batch(files, workers=workers, env=_env())
    project = _project_name(source)
    with Store() as store:
        for result in compiled.values():
            override_store.apply(result.plan, store, project)
        gap_store.save(store, gap_store.inventory([r.plan for r in compiled.values()]))
    names = _write_outputs(out, compiled)
    for program, result in compiled.items():
        typer.echo(
            f"{program}: {len(result.plan.graph)} operadores, "
            f"{len(result.plan.gaps)} firmas con hueco"
        )
    cache.save(out, key, names)
    typer.echo(f"Salida en {out}")


@app.command()
def metrics(
    source: Annotated[Path, typer.Argument(help="Archivo .sas o carpeta con programas.")],
    out: Annotated[Path, typer.Option("--out", help="Carpeta de salida.")] = Path("out"),
    check: Annotated[
        bool, typer.Option("--check", help="Falla si una métrica empeora frente a la línea base.")
    ] = False,
    baseline: Annotated[Path, typer.Option("--baseline", help="Archivo de la línea base.")] = Path(
        "metrics"
    )
    / "baseline.json",
    write_baseline: Annotated[
        bool, typer.Option("--write-baseline", help="Guarda estas cifras como línea base.")
    ] = False,
    razon: Annotated[
        str, typer.Option("--razon", help="Motivo escrito al cambiar la línea base.")
    ] = "",
) -> None:
    """Imprime las métricas y las guarda en `out/metrics.json` y `out/diagnostico.md`."""
    files = _collect(source)
    if not files:
        typer.echo("No hay programas SAS en la fuente.")
        raise typer.Exit(code=1)
    started = time.perf_counter()
    compiled, analysis = compile_batch(files, env=_env())
    report = metrics_mod.compute(compiled, files, analysis)
    report["total"]["tiempo_compilacion_s"] = round(time.perf_counter() - started, 1)
    if write_baseline:
        if not razon:
            raise typer.BadParameter("cambiar la línea base exige --razon")
        baseline.parent.mkdir(parents=True, exist_ok=True)
        saved = {"razon": razon, "total": report["total"]}
        baseline.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
        typer.echo(f"Línea base guardada en {baseline}")
    if check:
        problems = trinquete.check(report, json.loads(baseline.read_text(encoding="utf-8")))
        if problems:
            typer.echo("Trinquete: una métrica empeora:")
            for problem in problems:
                typer.echo(f"  - {problem}")
            raise typer.Exit(code=1)
        typer.echo("Trinquete: ninguna métrica empeora frente a la línea base.")
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "diagnostico.md").write_text(
        diagnostics_mod.render(diagnostics_mod.build(compiled), report), encoding="utf-8"
    )
    total = report["total"]
    typer.echo(
        f"Programas {total['programas']}, pasos SAS {total['pasos_sas']}, "
        f"nodos SAS {total['nodos_sas']}, componentes {total['componentes']}, "
        f"pasos por componente {total['pasos_por_componente']}, "
        f"nodos por componente {total['nodos_por_componente']}, tJava {total['pct_tjava']} %"
    )
    typer.echo(f"Métricas en {out / 'metrics.json'} y diagnóstico en {out / 'diagnostico.md'}")


@app.command()
def lineage(
    source: Annotated[Path, typer.Argument(help="Archivo .sas o carpeta con programas.")],
) -> None:
    """Propone oleadas de ejecución según las tablas permanentes que escribe y lee cada programa."""
    files = _collect(source)
    if not files:
        typer.echo("No hay programas SAS en la fuente.")
        raise typer.Exit(code=1)
    compiled, _ = compile_batch(files, env=_env())
    for number, wave in enumerate(lineage_mod.waves(compiled), 1):
        typer.echo(f"Oleada {number}: " + ", ".join(wave))


@app.command()
def explain(
    ref: Annotated[str, typer.Argument(help="Archivo y línea, por ejemplo programa.sas:120.")],
) -> None:
    """Qué operadores, pasadas, huecos y notas tiene una línea del programa."""
    archivo, _, linea = ref.rpartition(":")
    if not archivo or not linea.isdigit():
        raise typer.BadParameter("usa archivo:línea, por ejemplo programa.sas:120")
    try:
        typer.echo(explain_mod.explicar(Path(archivo), int(linea), env=_env()))
    except (FileNotFoundError, ValueError) as error:
        raise typer.BadParameter(str(error)) from error


@app.command()
def intake(
    source: Annotated[Path, typer.Argument(help="Carpeta, ZIP o archivo SAS a importar.")],
) -> None:
    """Importa un lote a corpus/inbox: UTF-8, sin secretos, compilado y con sus huecos."""
    try:
        resultado = intake_mod.intake(source, env=_env())
    except (ImportError_, FileNotFoundError) as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(
        f"Lote: {resultado.carpeta}\n"
        f"  archivos={resultado.archivos} omitidos={resultado.omitidos} "
        f"programas={resultado.programas}\n"
        f"  líneas con secretos redactadas={resultado.lineas_redactadas}\n"
        f"  codificaciones convertidas a UTF-8={resultado.codificaciones or 'ninguna'}\n"
        f"  huecos registrados={resultado.huecos}"
    )


if __name__ == "__main__":
    app()
