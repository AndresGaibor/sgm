"""`plan_a_jobs` añade el Job de control solo cuando el programa tiene control dinámico."""

from __future__ import annotationsfrom sgm.cli_migrar import _base_del_programafrom sgm.compile import compile_filefrom sgm.frontend.program import analyze_programfrom sgm.talend_item.desde_plan import plan_a_jobsCON_CONTROL = (
    "data b; x = 1; run;\n"
    "%macro m(x);\n"
    "%if &x = 1 %then %do;\n"
    "data c; set a; run;\n"
    "%end;\n"
    "%mend m;\n"
    "data a; set b; run;\n"
    "%m(&sysparm);\n"
)
SIN_CONTROL = "data a; set b; run;\n"


def _pendientes_control(resultado) -> list[str]:
    return [p.codigo for p in resultado.pendientes if p.codigo.startswith("P-CONTROL")]


def _plan(texto: str):
    analisis = analyze_program({"d.sas": texto})
    return compile_file(analisis, "d.sas", _base_del_programa(texto, set())).plan


def test_control_dinamico_sin_proyecto_no_emite_job_de_control() -> None:
    resultado = plan_a_jobs(_plan(CON_CONTROL), {})

    assert [j.nombre for j in resultado.jobs] == ["job_d"]
    assert "P-CONTROL-PROYECTO" in [p.codigo for p in resultado.pendientes]


def test_control_dinamico_con_proyecto_anade_job_padre_que_llama_al_de_datos() -> None:
    resultado = plan_a_jobs(_plan(CON_CONTROL), {}, proyecto="Proy")

    nombres = [j.nombre for j in resultado.jobs]
    assert "job_d" in nombres
    assert len(nombres) == 2
    padre = next(j for j in resultado.jobs if j.nombre != "job_d")
    llamadas = [n for n in padre.nodos if n.componente == "tRunJob"]
    assert any("job_d" in str(n.parametros) for n in llamadas)
    assert not _pendientes_control(resultado)


def test_programa_sin_control_dinamico_no_cambia_sus_jobs() -> None:
    resultado = plan_a_jobs(_plan(SIN_CONTROL), {})

    assert [j.nombre for j in resultado.jobs] == ["job_d"]
    assert not _pendientes_control(resultado)
