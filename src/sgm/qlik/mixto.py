"""`sgm migrar --destino qlik-mixto`: el script se parte y los tramos de datos puros van a DataFlow.

Cada tramo aceptado por `tramos_dataflow` se sustituye en el script por su intercambio en QVD
(`script/puentes.py`). La salida es `<programa>.parteN.qvs` (script), `dfw/puenteN.dfw` (DataFlow,
solo validación estructural local: no es importable) y `cadena.json` con el orden de recarga.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from sgm.ir.models import Plan
from sgm.qlik.mixto_tramos import MAXIMO_POR_DEFECTO, UMBRAL_POR_DEFECTO, Tramo, tramos_dataflow
from sgm.qlik.script.emisor import ENTORNO, emitir_plan
from sgm.qlik.script.escritor import escribir_con_traza
from sgm.qlik.script.migrar import escribir_informes, plan_de
from sgm.qlik.script.modelo import Programa
from sgm.qlik.script.puentes import Puente
from sgm.seguridad.compuerta_migracion import publicar_con_revision

CABECERA = f"SET ErrorMode = 1;\n{ENTORNO}\n"
_MARCA = re.compile(r"^// SGM-MIXTO-CORTE (\d+)\r?$", re.M)


@dataclass
class ResultadoMixto:
    carpeta: Path
    partes: int = 0
    dataflow: int = 0
    error: str | None = None
    fallo_seguridad: str | None = None
    hallazgos_seguridad: tuple = field(default_factory=tuple)


def _partes(script: str) -> tuple[list[str], list[int]]:
    """Textos de cada parte del script y el índice del puente que sigue a cada una.

    Las conexiones `LIB CONNECT` se repiten al principio de las partes posteriores: el escritor
    las deduplica en el script entero, y cada parte es un script de Qlik independiente.
    """
    trozos = _MARCA.split(script)
    conexiones = "".join(dict.fromkeys(
        linea + "\n" for linea in script.splitlines() if linea.lstrip().startswith("LIB CONNECT")))
    textos = [trozos[0]] + [CABECERA + conexiones + trozo for trozo in trozos[2::2]]
    return textos, [int(i) for i in trozos[1::2]]


def _cadena(nombre: str, indices: list[int], puentes: dict[int, dict]) -> list[dict]:
    """Orden de recarga: script, puente, script, … tal como quedó el texto."""
    cadena: list[dict] = []
    for n in range(len(indices) + 1):
        cadena.append({"orden": len(cadena) + 1, "tipo": "script",
                       "archivo": f"{nombre}.parte{n + 1}.qvs"})
        if n < len(indices):
            puente = puentes[indices[n]]
            cadena.append({"orden": len(cadena) + 1, "tipo": "dataflow",
                           "archivo": f"dfw/puente{indices[n]}.dfw",
                           "entradas": puente["entradas"], "salidas": puente["salidas"]})
    return cadena


def _guia(nombre: str, cadena: list[dict]) -> str:
    lineas = [f"# Despliegue de {nombre} (modo qlik-mixto)", "",
              "Orden de la cadena de recarga:", ""]
    lineas += [f"{a['orden']}. {a['tipo']}: `{a['archivo']}`" for a in cadena]
    lineas += [
        "",
        "- Cada `.dfw` solo valida la estructura en local: NO es importable. Súbalo por la",
        "  interfaz de Qlik y enlace sus fuentes y destinos QVD según `cadena.json`.",
        "- Los QVD de intercambio se guardan en la ruta `vRutaPuentes` de `comun/entorno.*.qvs`.",
        "- Cree una cadena de tareas de recarga con este orden (task-chains-for-refresh).",
        "- Las variables `SET`/`LET` de una parte no pasan a la siguiente: cada `.qvs` es",
        "  un script propio. Revise las que usa la parte posterior.",
        "",
    ]
    return "\n".join(lineas)


def _escribir(destino: Path, nombre: str, programa, partes, cadena, dfw, traza) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for n, texto in enumerate(partes, 1):
        (destino / f"{nombre}.parte{n}.qvs").write_text(texto, encoding="utf-8", newline="\n")
    if dfw:
        (destino / "dfw").mkdir(exist_ok=True)
    for indice, dato in dfw.items():
        (destino / "dfw" / f"puente{indice}.dfw").write_text(
            json.dumps(dato, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (destino / "cadena.json").write_text(
        json.dumps(cadena, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (destino / "guia-despliegue.md").write_text(_guia(nombre, cadena), encoding="utf-8",
                                                newline="\n")
    escribir_informes(programa, traza, destino)


def compilar_mixto(
    texto: str,
    nombre: str,
    umbral: int = UMBRAL_POR_DEFECTO,
    maximo: int = MAXIMO_POR_DEFECTO,
    externos: dict[str, str] | None = None,
    bloques: list[tuple[int, str]] | None = None,
) -> tuple[Plan, Programa, list[Tramo], str, list[dict]]:
    """Plan, programa Qlik, tramos aceptados para DataFlow, script con cortes y traza."""
    plan, limpio = plan_de(texto, nombre, externos)
    aceptados = [t for t in tramos_dataflow(plan, umbral, maximo) if t.motivo is None]
    puentes = [Puente(i, frozenset(t.operadores), t.entradas, t.salidas)
               for i, t in enumerate(aceptados, 1)]
    programa = emitir_plan(plan, nombre, fuente=limpio, bloques=bloques,
                           puentes=puentes or None)
    script, traza = escribir_con_traza(programa)
    return plan, programa, aceptados, script, traza


def migrar_mixto(
    texto: str,
    nombre: str,
    out: Path,
    umbral: int = UMBRAL_POR_DEFECTO,
    externos: dict[str, str] | None = None,
    bloques: list[tuple[int, str]] | None = None,
    maximo: int = MAXIMO_POR_DEFECTO,
) -> ResultadoMixto:
    """Escribe `<out>/<nombre>/qlik-mixto/`. No lanza: el error queda en el resultado."""
    carpeta = out / nombre / "qlik-mixto"
    resultado = ResultadoMixto(carpeta)
    try:
        _, programa, aceptados, script, traza = compilar_mixto(
            texto, nombre, umbral, maximo, externos, bloques)
    except Exception as error:  # noqa: BLE001 — el comando no falla nunca; la causa va al resultado
        resultado.error = f"{type(error).__name__}: {error}"
        return resultado
    partes, indices = _partes(script)
    registro = {p["indice"]: p for p in programa.puentes}
    dfw = {i: aceptados[i - 1].dfw for i in indices}
    cadena = _cadena(nombre, indices, registro)
    resultado.partes, resultado.dataflow = len(partes), len(indices)
    compuerta = publicar_con_revision(
        carpeta, lambda destino: _escribir(destino, nombre, programa, partes, cadena, dfw, traza))
    if not compuerta.publicado:
        resultado.hallazgos_seguridad = compuerta.hallazgos
        resultado.fallo_seguridad = compuerta.motivo
    return resultado
