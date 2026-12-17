"""Interfaz de `sgm migrar` para programas individuales y carpetas."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from sgm.cli_migrar import migrar, validate_backend
from sgm.cli_migrar_dataflow import migrar_dataflow
from sgm.cli_migrar_entradas import (
    DESTINOS,
    FAMILIAS,
    entradas,
    necesita_ingesta,
    preparar_programa,
)
from sgm.cli_migrar_mixto import migrar_qlik_mixto
from sgm.cli_migrar_script import migrar_qlik_script
from sgm.ir.bibliotecas import cargar_decisiones_libnames
from sgm.migrar.tablas_locales import cargar_tablas_locales, raiz_repositorio
from sgm.talend_item.desde_plan_conexion import cargar_contexto_dev


def _seguridad_fallida(resultado) -> bool:
    return bool(resultado.hallazgos_seguridad or resultado.fallo_seguridad)


def _informar_seguridad(resultado) -> None:
    for hallazgo in resultado.hallazgos_seguridad:
        typer.echo(
            f"  seguridad: {hallazgo.archivo}:{hallazgo.linea}: {hallazgo.tipo}; "
            "valor oculto, paquete no publicado"
        )
    if resultado.fallo_seguridad:
        typer.echo(f"  seguridad: {resultado.fallo_seguridad}; paquete no publicado")


def _sas_programs(source_dir: Path, output_dir: Path) -> list[Path]:
    """Lista archivos SAS en orden estable, sin volver a leer una salida anidada."""
    source_root = source_dir.resolve()
    output_root = output_dir.resolve()
    try:
        output_relative = output_root.relative_to(source_root).parts
    except ValueError:
        output_relative = ()
    exclude_output = bool(output_relative)

    programs = [
        path
        for path in source_dir.rglob("*")
        if path.is_file()
        and path.suffix.casefold() == ".sas"
        and not (exclude_output and path.resolve().is_relative_to(output_root))
    ]
    return sorted(
        programs,
        key=lambda path: (
            path.relative_to(source_dir).as_posix().casefold(),
            path.relative_to(source_dir).as_posix(),
        ),
    )


def _leer_externos(carpeta: Path | None) -> dict[str, str] | None:
    """Archivos `.sas` de `--externos`, por nombre: aportan macros que el proyecto no define."""
    if carpeta is None:
        return None
    return {
        f"externo/{ruta.relative_to(carpeta).as_posix()}": ruta.read_text(
            encoding="utf-8", errors="replace"
        )
        for ruta in sorted(carpeta.rglob("*.sas"))
    }


def _migrar_ingesta(fuentes, out, familias, externos, **opciones) -> None:
    """Migra a Talend cada proyecto de `.cpf`, `.zip` o carpetas: el SAS sale del CPF."""
    lista, omitidas = entradas(fuentes, familias)
    if not lista:
        typer.echo("No hay proyectos .cpf ni .sas en las entradas.")
        raise typer.Exit(code=1)
    resultados, ilegibles = [], 0
    for entrada in lista:
        try:
            ruta, _ = preparar_programa(entrada, out / ".entradas")
        except ValueError as error:
            ilegibles += 1
            typer.echo(f"{entrada.name}: no se pudo leer ({error})")
            continue
        resultados.append(migrar(ruta, out, externos=externos, **opciones))
    typer.echo(
        f"{len(resultados)} programa(s), {sum(len(r.jobs) for r in resultados)} Job(s), "
        f"{sum(len(r.pendientes) for r in resultados)} pendiente(s). Informes en {out}."
    )
    if ilegibles:
        typer.echo(f"{ilegibles} proyecto(s) ilegible(s).")
    if omitidas:
        typer.echo(f"{omitidas} versión(es) anterior(es) omitida(s); use --familias todas.")
    bloqueados = [r for r in resultados if _seguridad_fallida(r)]
    if bloqueados:
        typer.echo(f"Compuerta de seguridad: {len(bloqueados)} paquete(s) no publicado(s).")
        for resultado in bloqueados:
            _informar_seguridad(resultado)
        raise typer.Exit(code=1)


def migrar_command(
    fuentes: Annotated[
        list[Path],
        typer.Argument(help="Archivos .sas o .cpf, carpetas o .zip con proyectos."),
    ],
    destino: Annotated[
        str, typer.Option("--destino", help=f"Destino: {', '.join(DESTINOS)}.")
    ] = "talend",
    workers: Annotated[
        int, typer.Option("--workers", min=1, help="Procesos en paralelo (qlik-dataflow).")
    ] = 1,
    familias: Annotated[
        str,
        typer.Option(
            "--familias",
            help="'ultimas' migra la última versión de cada proyecto; 'todas', todas.",
        ),
    ] = "ultimas",
    externos: Annotated[
        Path | None,
        typer.Option(
            "--externos",
            help="Carpeta con .sas que definen macros que el proyecto llama y no define.",
        ),
    ] = None,
    out: Annotated[Path, typer.Option("--out", help="Carpeta base de salida.")] = Path("out"),
    esquemas: Annotated[
        Path | None,
        typer.Option("--esquemas", help="Carpeta de esquemas del entorno, como la de env/schemas."),
    ] = None,
    muestra: Annotated[
        Path | None,
        typer.Option("--muestra", help="Carpeta con archivos de muestra de las entradas."),
    ] = None,
    tablas_locales: Annotated[
        Path | None, typer.Option("--tablas-locales", help="Configuración de tablas locales.")
    ] = None,
    backend: Annotated[
        str, typer.Option("--backend", help="'archivos' (por omisión) o 'talend'.")
    ] = "archivos",
    contexto_dev: Annotated[
        Path | None,
        typer.Option(
            "--contexto-dev",
            help=(
                "JSON con variables de conexión no sensibles para Impala o "
                "Postgres en el grupo DEV."
            ),
        ),
    ] = None,
    libnames_decision: Annotated[
        Path | None,
        typer.Option(
            "--libnames",
            help=(
                "YAML con la base explícita de cada LIBNAME. Busca "
                "decisiones/<programa>.libnames.yaml por defecto."
            ),
        ),
    ] = None,
) -> None:
    """Migra SAS, CPF, ZIP o carpetas al destino elegido, con un paquete por programa."""
    faltan = [str(f) for f in fuentes if not f.is_file() and not f.is_dir()]
    if faltan:
        raise typer.BadParameter(f"no existe el programa o la carpeta: {', '.join(faltan)}")
    if destino not in DESTINOS:
        raise typer.BadParameter(f"destino desconocido: {destino}; use {', '.join(DESTINOS)}")
    if familias not in FAMILIAS:
        raise typer.BadParameter(f"--familias admite {', '.join(FAMILIAS)}")
    if externos is not None and not externos.is_dir():
        raise typer.BadParameter(f"no existe la carpeta de externos: {externos}")
    lista_externos = _leer_externos(externos)
    source = fuentes[0]
    if libnames_decision is not None:
        if len(fuentes) != 1 or source.is_dir():
            raise typer.BadParameter("--libnames se acepta al migrar un solo programa")
        if not libnames_decision.is_file():
            raise typer.BadParameter(f"no existe el archivo de decisiones: {libnames_decision}")
        try:
            cargar_decisiones_libnames(libnames_decision)
        except (ValueError, OSError) as error:
            raise typer.BadParameter(str(error), param_hint="--libnames") from error
    if esquemas is not None and not esquemas.is_dir():
        raise typer.BadParameter(f"no existe la carpeta de esquemas: {esquemas}")
    if muestra is not None and not muestra.is_dir():
        raise typer.BadParameter(f"no existe la carpeta de muestra: {muestra}")
    validate_backend(backend)
    if tablas_locales is not None:
        try:
            cargar_tablas_locales(tablas_locales, raiz_repositorio())
        except (ValueError, OSError) as error:
            raise typer.BadParameter(str(error), param_hint="--tablas-locales") from error
    if contexto_dev is not None:
        try:
            cargar_contexto_dev(contexto_dev)
        except (ValueError, OSError) as error:
            raise typer.BadParameter(str(error), param_hint="--contexto-dev") from error

    if destino in ("qlik-script", "qlik-dataflow", "qlik-mixto"):
        lista, omitidas = entradas(fuentes, familias)
        if not lista:
            typer.echo("No hay proyectos .cpf ni .sas en las entradas.")
            raise typer.Exit(code=1)
        if destino == "qlik-script":
            migrar_qlik_script(lista, out, lista_externos, omitidas)
        elif destino == "qlik-dataflow":
            migrar_dataflow(lista, out, workers, omitidas, lista_externos)
        else:
            migrar_qlik_mixto(lista, out, lista_externos, omitidas)
        return

    opciones = {
        "esquemas": esquemas,
        "muestra": muestra,
        "backend": backend,
        "tablas_locales": tablas_locales,
        "contexto_dev": contexto_dev,
    }
    if necesita_ingesta(fuentes):
        _migrar_ingesta(fuentes, out, familias, lista_externos, **opciones)
        return

    if source.is_file():
        resultado = migrar(
            source,
            out,
            esquemas=esquemas,
            muestra=muestra,
            backend=backend,
            tablas_locales=tablas_locales,
            contexto_dev=contexto_dev,
            libnames_decision=libnames_decision,
            externos=lista_externos,
        )
        salida = (
            "paquete no publicado por seguridad"
            if _seguridad_fallida(resultado)
            else f"salida en {resultado.carpeta}"
        )
        typer.echo(
            f"{source.name}: {len(resultado.jobs)} Job(s), "
            f"{len(resultado.pendientes)} pendiente(s), "
            f"{salida}"
        )
        if _seguridad_fallida(resultado):
            _informar_seguridad(resultado)
            raise typer.Exit(code=1)
        if resultado.pendientes:
            typer.echo(f"  ver {resultado.carpeta / 'pendientes.md'}")
        return

    programs = _sas_programs(source, out)
    if not programs:
        typer.echo(f"No hay programas SAS (.sas) en {source}.")
        return

    results = [
        migrar(
            program,
            out / program.relative_to(source).parent,
            esquemas=esquemas,
            muestra=muestra,
            backend=backend,
            tablas_locales=tablas_locales,
            contexto_dev=contexto_dev,
            externos=lista_externos,
        )
        for program in programs
    ]
    job_count = sum(len(result.jobs) for result in results)
    pending_count = sum(len(result.pendientes) for result in results)
    typer.echo(
        f"{len(results)} programa(s), {job_count} Job(s), "
        f"{pending_count} pendiente(s). Informes por programa en {out}."
    )
    typer.echo("Recorrido por ruta relativa; el orden no representa dependencias de ejecución.")
    bloqueados = [resultado for resultado in results if _seguridad_fallida(resultado)]
    if bloqueados:
        typer.echo(f"Compuerta de seguridad: {len(bloqueados)} paquete(s) no publicado(s).")
        for resultado in bloqueados:
            _informar_seguridad(resultado)
    programs_with_pending = sum(bool(result.pendientes) for result in results)
    if programs_with_pending:
        typer.echo(
            f"Revise pendientes.md y cobertura.md en las salidas de "
            f"{programs_with_pending} programa(s)."
        )
    if bloqueados:
        raise typer.Exit(code=1)


__all__ = ["migrar_command"]
