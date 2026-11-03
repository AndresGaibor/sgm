"""Piezas base del traductor en línea de SAS a Java: errores, plantillas de funciones y guardas de nulo."""

import re
from pathlib import Path

import yaml

FUNCTIONS_DIR = Path(__file__).resolve().parents[3] / "rules" / "sas" / "functions"

def _plantillas() -> tuple[dict[str, str], dict[str, str]]:
    """Plantillas Java de las funciones simples y su aviso, leídas de `rules/sas/functions/`."""
    plantillas: dict[str, str] = {}
    avisos: dict[str, str] = {}
    for path in sorted(FUNCTIONS_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if "java" in data:
            plantillas[data["sas"]] = data["java"]
            avisos[data["sas"]] = data.get("warning", "")
    return plantillas, avisos

class _Unsupported(Exception):
    pass

# Funciones de una línea (`rules/sas/functions/`, F1.4): plantilla Java y aviso de nulos.
_FUNCS, _FUNCS_AVISO = _plantillas()

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _guard(value: str, expr: str) -> str:
    """Función con guarda de nulo: un argumento missing da null (como en SAS, el resultado es missing)."""
    return f"({value} == null ? null : {expr})"

TEXT_TYPE_WARNING = "tipo no confirmado: se asumió texto; confirmar con el esquema real"


def _text_is(column: str, literal: str) -> str:
    """Igualdad null-safe de una columna con un literal de texto (SAS: ausente equivale a blanco)."""
    if literal == '""':
        return f"({column} == null || {column}.trim().isEmpty())"
    return f"{literal}.equals({column})"
