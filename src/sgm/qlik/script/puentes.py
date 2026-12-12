"""Modo mixto: los operadores de un tramo que ejecuta DataFlow no se emiten como script.

Antes del tramo, el script guarda en QVD sus entradas (los datos que llegan de fuera y las lecturas
del propio tramo) y marca el corte con `MARCA_CORTE`. Tras la última operación del tramo, recarga
sus salidas desde los QVD que DataFlow escribe. Así cada parte del script es autocontenida.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from sgm.ir.models import Plan
from sgm.qlik.script.contexto import Contexto
from sgm.qlik.script.modelo import Sentencia

MARCA_CORTE = "// SGM-MIXTO-CORTE"
VARIABLE_RUTA = "vRutaPuentes"
RUTA_PUENTES = f"$({VARIABLE_RUTA})"
DESCRIPCION_RUTA = "carpeta de QVD que intercambian el script y DataFlow en el modo mixto"


@dataclass(frozen=True)
class Puente:
    """Un tramo de DataFlow: sus operadores y los productores de datos que cruzan su frontera."""

    indice: int
    operadores: frozenset[str]
    entradas: tuple[str, ...]  # ids de operadores fuera del tramo cuya tabla entra en él
    salidas: tuple[str, ...]  # ids de operadores del tramo cuya tabla usa el resto del script


def _qvd(indice: int, rol: str, tabla: str) -> str:
    seguro = re.sub(r"\W", "_", tabla)
    return f"{RUTA_PUENTES}/puente{indice}/{rol}_{seguro}.qvd"


class Cortes:
    """Estado del modo mixto mientras el emisor recorre el plan; sin puentes no hace nada."""

    def __init__(self, puentes: list[Puente], plan: Plan, ctx: Contexto) -> None:
        self.plan, self.ctx = plan, ctx
        self.por_op = {op: p for p in puentes for op in p.operadores}
        # Las lecturas sin productor (de una librería o de motor) las carga el script: no hay
        # operador anterior que las deje en QVD, así que se emiten antes del corte.
        self.leidas = {
            op
            for p in puentes
            for op in p.operadores
            if plan.graph.operator(op).kind == "read" and not ctx.preds[op]
        }
        self.registro: dict[int, dict] = {}
        self.abiertos: set[int] = set()
        self.cerrados: set[int] = set()

    def cubre(self, op_id: str) -> bool:
        """`True` si el operador lo ejecuta DataFlow y el script solo lo cuenta como emitido."""
        return op_id in self.por_op and op_id not in self.leidas

    def pasar(self, op_id: str, emitir: Callable[[str], list[Sentencia]]) -> list[Sentencia]:
        puente = self.por_op[op_id]
        salida: list[Sentencia] = []
        if puente.indice not in self.abiertos:
            self.abiertos.add(puente.indice)
            salida += self._entrar(puente, emitir)
        self.ctx.emitidos.add(op_id)
        if puente.indice not in self.cerrados and puente.operadores <= self.ctx.emitidos:
            self.cerrados.add(puente.indice)
            salida += self._salir(puente)
        return salida

    def _entrar(self, puente: Puente, emitir: Callable[[str], list[Sentencia]]) -> list[Sentencia]:
        origenes = (*puente.entradas, *sorted(self.leidas & puente.operadores))
        salida: list[Sentencia] = []
        for op_id in origenes:
            salida += emitir(op_id)
        entradas: list[dict] = []
        for op_id in origenes:
            tabla = self.ctx.tabla_de.get(op_id)
            if tabla is None:
                codigo = "P-PUENTE-SIN-TABLA"
                motivo = f"el operador {op_id} no crea tabla que cruce al tramo de DataFlow"
                salida.append(Sentencia(f"// Pendiente: {codigo} — {motivo}", None,
                                        "pendiente", codigo, motivo))
                continue
            qvd = _qvd(puente.indice, "entrada", tabla)
            salida.append(Sentencia(f"STORE [{tabla}] INTO [{qvd}] (qvd);"))
            salida += self.ctx.consumir(tabla)
            entradas.append({"tabla": tabla, "qvd": qvd})
        salida.append(Sentencia(f"{MARCA_CORTE} {puente.indice}"))
        self.registro[puente.indice] = {"indice": puente.indice, "entradas": entradas,
                                        "salidas": []}
        return salida

    def _salir(self, puente: Puente) -> list[Sentencia]:
        salida: list[Sentencia] = []
        salidas: list[dict] = []
        for op_id in puente.salidas:
            op = self.plan.graph.operator(op_id)
            tabla = self.ctx.tabla_salida(op)
            qvd = _qvd(puente.indice, "salida", tabla)
            salida.append(Sentencia(f"[{tabla}]:\nNoConcatenate\nLOAD * FROM [{qvd}] (qvd);"))
            self.ctx.registrar(op, tabla, None)
            # Una relectura dentro del tramo (un `read` de esa tabla) la ve el resto del script.
            for lector in self.ctx.succs[op_id]:
                if lector in puente.operadores and self.plan.graph.operator(lector).kind == "read":
                    self.ctx.tabla_de[lector] = tabla
            salidas.append({"tabla": tabla, "qvd": qvd})
        self.registro[puente.indice]["salidas"] = salidas
        return salida

    def registro_ordenado(self) -> list[dict]:
        return [self.registro[i] for i in sorted(self.registro)]
