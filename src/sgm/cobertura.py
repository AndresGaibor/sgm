"""Cobertura por destino (criterio C1): qué construcción SAS trata cada destino y con qué estado.

Las filas salen de los catálogos SAS (`rules/sas/catalogo/`) y, para los destinos Qlik, también de
los de Qlik (`rules/qlik/catalogo/`). El estado por destino viene solo de la tabla declarada en
`rules/cobertura/<destino>.yaml`, con su evidencia en el código. Lo que no está declarado es
`sin equivalente`: el informe no presume soporte.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DESTINOS = ("talend", "qlik-script", "qlik-dataflow", "qlik-mixto")
ESTADOS = ("soportada", "parcial", "sin equivalente")
SIN_DECLARAR = "sin tratamiento declarado para este destino"
NOTA_MIXTO = (
    "el modo mixto manda a DataFlow solo los tramos de datos puros; todo lo demás lo resuelve el "
    "script, así que su cobertura es la de `qlik-script`."
)
# Medición de corpus por destino: qué fichero de pendientes lista los casos sin traducir completa.
_PENDIENTES = {"talend": "migrar_pendientes.yaml", "qlik-script": "qlik_pendientes.yaml"}


@dataclass(frozen=True)
class Construccion:
    """Una entrada de catálogo: qué construcción es y qué página la respalda."""

    catalogo: str
    id: str
    nombre: str
    fuente: str
    estado_sas: str


@dataclass(frozen=True)
class Fila(Construccion):
    """Construcción con su estado en el destino y la evidencia de ese estado."""

    estado: str = "sin equivalente"
    nota: str = SIN_DECLARAR
    evidencia: str = ""


@dataclass(frozen=True)
class Informe:
    destino: str
    filas: list[Fila] = field(default_factory=list)
    nota: str = ""
    pendientes: dict[str, int] = field(default_factory=dict)


def construcciones_disponibles(raiz: Path, qlik: bool = True) -> list[Construccion]:
    """Lee las entradas de los catálogos SAS y, si `qlik`, las de los catálogos Qlik."""
    carpetas = [raiz / "rules" / "sas" / "catalogo"]
    if qlik:
        carpetas.append(raiz / "rules" / "qlik" / "catalogo")
    salida: list[Construccion] = []
    for carpeta in carpetas:
        for ruta in sorted(carpeta.glob("*.yaml")):
            datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
            for entrada in datos.get("entries", []):
                salida.append(
                    Construccion(
                        catalogo=datos["id"],
                        id=entrada["id"],
                        nombre=entrada.get("nombre", entrada["id"]),
                        fuente=entrada.get("fuente", ""),
                        estado_sas=entrada.get("estado", ""),
                    )
                )
    return salida


def tabla_declarada(destino: str, raiz: Path) -> dict[tuple[str, str], tuple[str, str, str]]:
    """Mapa (catálogo, id) -> (estado, nota, evidencia) de `rules/cobertura/<destino>.yaml`."""
    ruta = raiz / "rules" / "cobertura" / f"{destino}.yaml"
    if not ruta.exists():
        return {}
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return {
        (e["catalogo"], e["id"]): (e["estado"], e["nota"], e["evidencia"])
        for e in datos.get("entries", [])
    }


def clasificar(
    construcciones: list[Construccion],
    declaradas: dict[tuple[str, str], tuple[str, str, str]],
) -> list[Fila]:
    """Asigna a cada construcción su estado declarado, o `sin equivalente` si no hay declaración."""
    filas: list[Fila] = []
    for c in construcciones:
        estado, nota, evidencia = declaradas.get(
            (c.catalogo, c.id), ("sin equivalente", SIN_DECLARAR, "")
        )
        if estado not in ESTADOS:
            raise ValueError(f"estado no válido para {c.catalogo}/{c.id}: {estado!r}")
        filas.append(
            Fila(
                catalogo=c.catalogo,
                id=c.id,
                nombre=c.nombre,
                fuente=c.fuente,
                estado_sas=c.estado_sas,
                estado=estado,
                nota=nota,
                evidencia=evidencia,
            )
        )
    return filas


def informe(destino: str, raiz: Path) -> Informe:
    """Informe de cobertura de un destino. `qlik-mixto` hereda la tabla de `qlik-script`."""
    if destino not in DESTINOS:
        raise ValueError(f"destino desconocido: {destino!r}")
    base = "qlik-script" if destino == "qlik-mixto" else destino
    construcciones = construcciones_disponibles(raiz, qlik=destino.startswith("qlik"))
    filas = clasificar(construcciones, tabla_declarada(base, raiz))
    nota = NOTA_MIXTO if destino == "qlik-mixto" else ""
    return Informe(destino=destino, filas=filas, pendientes=_pendientes(base, raiz), nota=nota)


def _pendientes(destino: str, raiz: Path) -> dict[str, int]:
    """Cuenta los motivos de los casos del corpus que no traducen completo, por código."""
    nombre = _PENDIENTES.get(destino)
    if nombre is None:
        return {}
    ruta = raiz / "tests" / "corpus" / nombre
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    cuenta: dict[str, int] = {}
    for valor in datos.values():
        for motivo in _motivos(str(valor)):
            cuenta[motivo] = cuenta.get(motivo, 0) + 1
    return dict(sorted(cuenta.items()))


def _motivos(valor: str) -> list[str]:
    """`pendiente: A,B` da los códigos A y B; cualquier otro valor cuenta como un único motivo."""
    tipo, _, resto = valor.partition(":")
    if tipo.strip() == "pendiente":
        return [c.strip() for c in resto.split(",") if c.strip()]
    return [tipo.strip()]
