"""Particionado del ControlIR en tramos DataFlow para el destino qlik-mixto."""

from __future__ import annotations

from sgm.compile import compile_project
from sgm.control.modelo import Bloque, Lit, PasoDatos, Si
from sgm.qlik.mixto_tramos import tramos_dataflow

PROGRAMA = (
    "proc sql; create table work.out as select cliente_id, sum(saldo) as total "
    "from ejemplo_lz.clientes where saldo>0 group by cliente_id; quit;"
    "data work.x; set work.out; z=total*2; run;"
)


def _plan(source: str):
    compiled, _ = compile_project({"p.sas": source})
    return compiled["p.sas"].plan


def test_contiguous_stretch_with_three_processors_becomes_a_tramo():
    tramos = tramos_dataflow(_plan(PROGRAMA))
    assert len(tramos) == 1
    assert tramos[0].procesadores == 3
    assert tramos[0].dfw is not None
    assert tramos[0].motivo is None


def test_stretch_below_threshold_is_rejected_with_reason():
    tramos = tramos_dataflow(_plan(PROGRAMA), umbral=4)
    assert tramos[0].dfw is None
    assert tramos[0].motivo == "menos de 4 procesadores"


def test_dynamic_control_splits_stretches_and_keeps_its_operators_out():
    plan = _plan(PROGRAMA)
    ev = plan.control.evidence
    plan.control = Bloque(
        cuerpo=(
            PasoDatos(operadores=("op00001", "op00002", "op00003"), evidence=ev),
            Si(
                cond=Lit(value=1, evidence=ev),
                entonces=Bloque(
                    cuerpo=(PasoDatos(operadores=("op00004", "op00005"), evidence=ev),),
                    evidence=ev,
                ),
                sino=None,
                evidence=ev,
            ),
        ),
        evidence=ev,
    )
    tramos = tramos_dataflow(plan, umbral=2)
    assert [t.operadores for t in tramos] == [("op00001", "op00002", "op00003")]


def _acotado(plan, operadores: tuple[str, ...]):
    ev = plan.control.evidence
    plan.control = Bloque(cuerpo=(PasoDatos(operadores=operadores, evidence=ev),), evidence=ev)
    return plan


def test_output_consumed_outside_becomes_a_boundary_exit_of_its_producer():
    tramo = tramos_dataflow(_acotado(_plan(PROGRAMA), ("op00001", "op00002", "op00003")), umbral=2)[0]
    assert tramo.dfw is not None
    assert tramo.entradas == ()
    assert tramo.salidas == ("op00003",)


def test_entry_into_a_source_node_is_dropped_and_its_producer_is_reported():
    tramo = tramos_dataflow(_acotado(_plan(PROGRAMA), ("op00004", "op00005")), umbral=1)[0]
    assert tramo.dfw is not None
    assert tramo.entradas == ("op00003",)


def test_entry_into_a_processor_gets_a_boundary_source():
    tramo = tramos_dataflow(_acotado(_plan(PROGRAMA), ("op00005",)), umbral=1)[0]
    assert tramo.dfw is not None
    assert tramo.entradas == ("op00003",)


def test_una_cadena_larga_se_parte_en_tramos_de_a_lo_sumo_quince_procesadores():
    pasos = ["data work.w1; set lib.s; x=1; run;"]
    pasos += [f"data work.w{n}; set work.w{n - 1}; x={n}; run;" for n in range(2, 19)]

    tramos = tramos_dataflow(_plan("\n".join(pasos)))
    aceptados = [t for t in tramos if t.motivo is None]

    assert all(t.procesadores <= 15 for t in tramos)
    assert len(aceptados) >= 2
