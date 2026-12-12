"""Contrato estructural del modelo ControlIR."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from sgm.control.modelo import Bin, Bloque, Lit, PasoDatos, Var
from sgm.ir.models import Evidence, Plan

EVIDENCE = Evidence("programa.sas", 1, 1, "archivo")


def test_expresiones_y_nodos_son_inmutables_y_llevan_evidencia() -> None:
    literal = Lit("uno", EVIDENCE)
    condition = Bin("=", Var("estado", EVIDENCE), literal, EVIDENCE)
    block = Bloque((PasoDatos(("op-1",), EVIDENCE),), EVIDENCE)

    assert condition.evidence == EVIDENCE
    assert block.cuerpo[0].evidence == EVIDENCE
    with pytest.raises(FrozenInstanceError):
        literal.value = "dos"  # type: ignore[misc]


def test_operador_binario_no_documentado_queda_rechazado() -> None:
    with pytest.raises(ValueError, match="desconocido"):
        Bin("XOR", Lit(1, EVIDENCE), Lit(2, EVIDENCE), EVIDENCE)


def test_plan_puede_transportar_control_sin_cambiar_sus_otros_campos() -> None:
    block = Bloque((), EVIDENCE)
    plan = Plan("programa", control=block)

    assert plan.control is block
    assert plan.program == "programa"
