"""Control dinámico (`plan.control`) traducido a un Job padre de Talend."""

from __future__ import annotationsfrom sgm.control.modelo import (    Abortar,    AsignarVar,    Bin,    Bloque,    Call,    Lit,    PasoDatos,    Pendiente,    Plantilla,    Repetir,    Si,    SqlMotor,    Var,)from sgm.ir.models import Evidencefrom sgm.talend_item.desde_control import control_a_jobfrom sgm.talend_item.modelo import JobEV = Evidence(file="p.sas", line_start=1, line_end=1, label=None)
MAPA = {"op00002": "job_datos"}


def _bloque(*nodos) -> Bloque:
    return Bloque(cuerpo=tuple(nodos), evidence=EV)


def _componentes(job: Job) -> dict[str, str]:
    return {n.unico: n.componente for n in job.nodos}


def test_sin_nodos_dinamicos_no_hay_job() -> None:
    control = _bloque(
        AsignarVar("n", Plantilla(("3",), EV), "global", EV),
        PasoDatos(("op00002",), EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert resultado.pendientes == []


def test_si_con_variable_dinamica_es_run_if_desde_el_componente_previo() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        Si(Bin("=", Var("x", EV), Lit("1", EV), EV), _bloque(PasoDatos(("op00002",), EV)), None, EV),
    )
    job = control_a_job(control, "programa", MAPA, "Proyecto", None).job
    assert job is not None
    assert _componentes(job)["tJava_1"] == "tJava"
    assert any(c.estilo == 6 and "globalMap.get" in str(c.parametros) for c in job.conexiones)
    assert any(n.componente == "tRunJob" for n in job.nodos)


def test_abortar_es_tdie_con_salida_del_jvm() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        Abortar(3, "motivo", EV),
    )
    job = control_a_job(control, "programa", MAPA, "Proyecto", None).job
    assert job is not None
    assert "tDie" in _componentes(job).values()


def test_paso_datos_llama_al_job_que_contiene_sus_operadores() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        PasoDatos(("op00002",), EV),
    )
    job = control_a_job(control, "programa", MAPA, "Proyecto", None).job
    assert job is not None
    run = next(n for n in job.nodos if n.componente == "tRunJob")
    assert "job_datos" in str(run.parametros)


def test_paso_datos_sin_job_conocido_es_pendiente() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        PasoDatos(("op_desconocido",), EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert any("P-CONTROL-PASO-SIN-JOB" in str(p.codigo) for p in resultado.pendientes)


def test_sql_motor_queda_pendiente_para_no_duplicar_la_ejecucion() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        SqlMotor("impala", Plantilla(("drop table t",), EV), None, False, EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert any("P-CONTROL-SQL" in str(p.codigo) for p in resultado.pendientes)


def test_repetir_queda_pendiente_sin_componente_tloop() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        Repetir("i", Lit("1", EV), Var("x", EV), Lit("1", EV), _bloque(PasoDatos(("op00002",), EV)), EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert any("P-CONTROL-REPETIR" in str(p.codigo) for p in resultado.pendientes)


def test_expresion_fuera_de_lo_soportado_es_pendiente() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        Si(Call("upcase", (Var("x", EV),), EV), _bloque(PasoDatos(("op00002",), EV)), None, EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert any("P-CONTROL-EXPR" in str(p.codigo) for p in resultado.pendientes)


def test_pendiente_del_control_se_reporta_sin_job() -> None:
    control = _bloque(
        AsignarVar("x", Var("y", EV), "global", EV),
        Pendiente("CALL EXECUTE", "P-CALL-EXECUTE", "sin equivalente", EV),
    )
    resultado = control_a_job(control, "programa", MAPA, "Proyecto", None)
    assert resultado.job is None
    assert any("P-CALL-EXECUTE" in str(p.codigo) for p in resultado.pendientes)
