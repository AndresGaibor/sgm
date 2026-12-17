"""Mide la aceptación estructural local de `.dfw` sobre el corpus fijo (tests/corpus).

Uso: uv run python tools/medir_dataflow_corpus.py [--corpus tests/corpus] [--salida ruta.json]

Un programa cuenta como aceptado si todos los componentes de su grafo DataFlow se serializan
con `serialize_local_dfw` (criterio de los hitos de PROGRESS.md). Se informa también la cifra
de componentes serializables. Es validación estructural local: no mide equivalencia SAS ni
importación o ejecución en Qlik.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from sgm.qlik.dataflow.project import translate_program

RAIZ = Path(__file__).resolve().parents[1]


def medir_programa(archivo: Path) -> dict[str, Any]:
    """Traduce un `programa.sas`; indica si todos sus componentes serializan y sus pendientes."""
    texto = archivo.read_text(encoding="utf-8")
    resultado = translate_program(archivo.parent.name, texto, [(1, "archivo")], "sas")
    return {
        "programa": archivo.parent.name,
        "requiere_revision": bool(
            resultado.requiere_script or resultado.external_requirements
            or resultado.unresolved_macros
        ),
        "macros_sin_definicion": resultado.unresolved_macros,
        "requisitos_externos": resultado.external_requirements,
        "error": resultado.error,
        "componentes": len(resultado.components),
        "serializables": len(resultado.serializable),
        "aceptado": bool(resultado.components) and len(resultado.serializable) == len(
            resultado.components
        ),
        "pendientes": dict(resultado.pending_kinds),
    }


def medir(corpus: Path) -> dict[str, Any]:
    """Recorre todos los `programa.sas` del corpus y agrega la aceptación y los pendientes."""
    filas = [medir_programa(archivo) for archivo in sorted(corpus.rglob("programa.sas"))]
    pendientes: Counter[str] = Counter()
    for fila in filas:
        pendientes.update(fila["pendientes"])
    macros: Counter[str] = Counter()
    externos: Counter[str] = Counter()
    for fila in filas:
        macros.update(fila["macros_sin_definicion"])
        externos.update(fila["requisitos_externos"])
    aceptados = sum(1 for fila in filas if fila["aceptado"])
    return {
        "programas": len(filas),
        "aceptados": aceptados,
        "aceptados_sin_bloqueos_externos": sum(
            1 for fila in filas if fila["aceptado"] and not fila["requiere_revision"]
        ),
        "macros_sin_definicion": dict(macros.most_common()),
        "requisitos_externos": dict(externos.most_common()),
        "no_serializables": len(filas) - aceptados,
        "componentes": sum(fila["componentes"] for fila in filas),
        "componentes_serializables": sum(fila["serializables"] for fila in filas),
        "con_error": sum(1 for fila in filas if fila["error"] is not None),
        "pendientes": dict(pendientes.most_common()),
        "detalle": filas,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--corpus", type=Path, default=RAIZ / "tests" / "corpus")
    parser.add_argument("--salida", type=Path, default=None)
    args = parser.parse_args()
    informe = medir(args.corpus)
    resumen = (
        f"{informe['aceptados']}/{informe['programas']} programas con .dfw serializable "
        f"({100 * informe['aceptados'] / max(informe['programas'], 1):.2f}%); "
        f"{informe['aceptados_sin_bloqueos_externos']} aceptados sin bloqueos externos detectados; "
        f"componentes serializables {informe['componentes_serializables']}/"
        f"{informe['componentes']}; {informe['con_error']} con error."
    )
    print(resumen)
    if args.salida is not None:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(
            json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
