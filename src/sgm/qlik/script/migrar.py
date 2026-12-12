"""`sgm migrar --destino qlik-script`: un programa SAS a su carpeta de salida con el `.qvs`.

La salida va por `publicar_con_revision`: una credencial en cualquier archivo bloquea la
publicación, igual que en el destino Talend.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from sgm.compile import compile_file, project_base
from sgm.frontend.program import analyze_program
from sgm.ir.models import Plan
from sgm.qlik.script import informes
from sgm.qlik.script.emisor import emitir_plan
from sgm.qlik.script.escritor import escribir_con_traza
from sgm.qlik.script.modelo import Programa
from sgm.qlik.script.puentes import Puente
from sgm.redaction import redact
from sgm.seguridad.compuerta_migracion import publicar_con_revision


@dataclass
class ResultadoScript:
    carpeta: Path
    estados: dict[str, int] = field(default_factory=dict)
    pendientes: list[tuple[str, str]] = field(default_factory=list)  # (código, motivo)
    hallazgos_seguridad: tuple = ()
    fallo_seguridad: str | None = None
    error: str | None = None


def _escribir(programa: Programa, script: str, traza: list[dict], carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{programa.nombre}.qvs").write_text(script, encoding="utf-8", newline="\n")
    escribir_informes(programa, traza, carpeta)


def escribir_informes(programa: Programa, traza: list[dict], carpeta: Path) -> None:
    """Entornos (`comun/`), informes de pendientes y decisiones, y la traza. Lo usan ambos modos."""
    comun = carpeta / "comun"
    comun.mkdir(exist_ok=True)
    for entorno in informes.ENTORNOS:
        (comun / f"entorno.{entorno}.qvs").write_text(
            informes.entorno_qvs(programa, entorno), encoding="utf-8", newline="\n")
    for nombre, texto in (
        ("pendientes.md", informes.pendientes_md(programa)),
        ("configuracion-pendiente.md", informes.configuracion_md(programa)),
        ("decisiones-tomadas.md", informes.decisiones_md(programa)),
        ("trace.json", json.dumps({"programa": programa.nombre, "traza": traza},
                                  ensure_ascii=False, indent=2) + "\n"),
    ):
        (carpeta / nombre).write_text(texto, encoding="utf-8", newline="\n")


def plan_de(texto: str, nombre: str, externos: dict[str, str] | None = None) -> tuple[Plan, str]:
    """SAS a `Plan` y al texto SAS ya redactado. Una falla del análisis es una excepción."""
    limpio = redact(texto, f"{nombre}.sas")
    externos_limpios = {k: redact(v, k) for k, v in (externos or {}).items()}
    analisis = analyze_program({f"{nombre}.sas": limpio}, externos_limpios or None)
    return compile_file(analisis, f"{nombre}.sas", project_base(), perfil="qlik").plan, limpio


def compilar_script(
    texto: str,
    nombre: str,
    externos: dict[str, str] | None = None,
    bloques: list[tuple[int, str]] | None = None,
    puentes: list[Puente] | None = None,
) -> tuple[Programa, str, list[dict]]:
    """SAS a `Programa`, texto del `.qvs` y traza. Una falla del análisis es una excepción."""
    plan, limpio = plan_de(texto, nombre, externos)
    programa = emitir_plan(plan, nombre, fuente=limpio, bloques=bloques, puentes=puentes)
    script, traza = escribir_con_traza(programa)
    return programa, script, traza


def migrar_script(
    texto: str,
    nombre: str,
    out: Path,
    externos: dict[str, str] | None = None,
    bloques: list[tuple[int, str]] | None = None,
) -> ResultadoScript:
    """Escribe `<out>/<nombre>/qlik-script/`. No lanza: el error queda en el resultado."""
    carpeta = out / nombre / "qlik-script"
    resultado = ResultadoScript(carpeta)
    try:
        programa, script, traza = compilar_script(texto, nombre, externos, bloques)
    except Exception as error:  # noqa: BLE001 — el comando no falla nunca; la causa va al resultado
        resultado.error = f"{type(error).__name__}: {error}"
        return resultado
    resultado.estados = dict(informes.resumen(programa))
    resultado.pendientes = [(s.codigo or "", s.motivo or "") for s in programa.sentencias()
                            if s.estado == "pendiente"]
    compuerta = publicar_con_revision(
        carpeta, lambda destino: _escribir(programa, script, traza, destino))
    if not compuerta.publicado:
        resultado.hallazgos_seguridad = compuerta.hallazgos
        resultado.fallo_seguridad = compuerta.motivo
    return resultado
