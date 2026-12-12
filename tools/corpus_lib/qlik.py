"""Anillo B de Qlik: migra cada caso `traducible` a `.qvs`, lo simula y compara con `esperado/`."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

from .caso import Caso
from .csv_tabla import comparar_con_guardado


@dataclass(frozen=True)
class ResultadoQlik:
    caso: str
    estado: str  # coincide | difiere | no_simulable | pendiente
    detalle: str = ""


def _comparar(caso: Caso, tablas: dict) -> list[str]:
    from types import SimpleNamespace

    diferencias: list[str] = []
    for salida in caso.salidas:
        tabla = tablas.get(salida.lower())
        if tabla is None:
            diferencias.append(f"el script no exporta {salida}")
            continue
        guardado = (caso.esperado / f"{salida}.csv")
        cabecera = guardado.read_text(encoding="utf-8").splitlines()[0].split(
            caso.delimitadores_salida.get(salida, ",")) if guardado.exists() else []
        # Los nombres de columna de SAS no distinguen mayúsculas: se compara con la grafía esperada.
        por_nombre = {c.casefold(): c for c in cabecera}
        vista = SimpleNamespace(
            columnas=[por_nombre.get(c.casefold(), c) for c in tabla.columnas],
            filas=[tuple("" if v is None else v for v in fila) for fila in tabla.filas],
        )
        delim = caso.delimitadores_salida.get(salida, ",")
        diferencias += comparar_con_guardado(
            caso.esperado / f"{salida}.csv", vista, caso.tolerancia, caso.orden_relevante,
            delimitador=delim,
        )
    return diferencias


def ejecutar_qlik(caso: Caso) -> ResultadoQlik:
    """Resultado de un caso: coincide, difiere, no_simulable o pendiente."""
    from sgm.qlik.script.migrar import compilar_script
    from sgm.qlik.script.simulador import SimuladorNoSoporta, simular

    texto = caso.programa.read_text(encoding="utf-8")
    try:
        programa, script, _ = compilar_script(texto, caso.nombre)
    except Exception as error:  # noqa: BLE001 — el informe nombra el fallo
        return ResultadoQlik(caso.nombre, "pendiente", f"error:{type(error).__name__}")
    if any(s.estado == "pendiente" for s in programa.sentencias()):
        codigos = sorted({s.codigo for s in programa.sentencias() if s.estado == "pendiente"})
        return ResultadoQlik(caso.nombre, "pendiente", ",".join(c or "?" for c in codigos))
    with tempfile.TemporaryDirectory() as tmp:
        try:
            tablas = simular(script, caso.entradas, Path(tmp))
        except SimuladorNoSoporta as error:
            return ResultadoQlik(caso.nombre, "no_simulable", str(error)[:120])
        except Exception as error:  # noqa: BLE001
            texto = f"simulador:{type(error).__name__}: {error}"
            return ResultadoQlik(caso.nombre, "difiere", texto[:160])
    diferencias = _comparar(caso, tablas)
    if diferencias:
        return ResultadoQlik(caso.nombre, "difiere", diferencias[0][:160])
    return ResultadoQlik(caso.nombre, "coincide")


def cargar_pendientes(corpus: Path) -> dict[str, str]:
    ruta = corpus / "qlik_pendientes.yaml"
    if not ruta.exists():
        return {}
    return yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
