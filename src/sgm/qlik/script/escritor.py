"""Escritura determinista del script: secciones `///$tab`, comentario de origen y pendientes."""

from __future__ import annotations

from sgm.qlik.script.modelo import Programa, Sentencia

_SANGRIA = "  "


def _comentario_origen(s: Sentencia) -> str | None:
    ev = s.evidencia
    if ev is None:
        return None
    rango = f"{ev.line_start}-{ev.line_end}" if ev.line_end != ev.line_start else f"{ev.line_start}"
    return f"// SAS {ev.file}:{rango}"


def _bloque_sas(texto: str) -> str:
    return "/*\n" + texto.replace("*/", "* /") + "\n*/"


def formatear(s: Sentencia) -> str:
    """Texto de una sentencia con su comentario de origen y, si no es exacta, su motivo."""
    lineas: list[str] = []
    origen = _comentario_origen(s)
    if origen and s.estado != "reemplazado" or (origen and s.texto.startswith("//")):
        lineas.append(origen)
    if s.estado == "parcial" and s.codigo:
        motivo = (s.motivo or "").removeprefix(f"{s.codigo}: ")
        lineas.append(f"// Parcial: {s.codigo} — {motivo}".rstrip(" —"))
    lineas.extend(s.texto.splitlines())
    if s.estado == "pendiente" and s.sas:
        lineas.extend(_bloque_sas(s.sas).splitlines())
    prefijo = _SANGRIA * s.sangria
    return "\n".join(prefijo + linea if linea else linea for linea in lineas)


def escribir_script(programa: Programa) -> str:
    """El `.qvs` completo, con salto de línea final."""
    trozos: list[str] = []
    for seccion in programa.secciones:
        trozos.append(f"///$tab {seccion.nombre}")
        trozos.append(f"TRACE Sección {seccion.nombre};")
        anterior: Sentencia | None = None
        for s in seccion.sentencias:
            repetida = (anterior is not None and s.texto.startswith("LIB CONNECT")
                        and (s.texto, s.sangria) == (anterior.texto, anterior.sangria))
            if not repetida:
                trozos.append(formatear(s))
            anterior = s
    return "\n".join(trozos) + "\n"
