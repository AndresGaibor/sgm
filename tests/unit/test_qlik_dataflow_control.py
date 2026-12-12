"""DataFlow deja fuera lo que depende de control dinámico (`QDF-REQUIERE-SCRIPT`)."""

from sgm.qlik.dataflow.project import translate_program

DINAMICO = """
data a; set work.entrada; run;
data _null_; set a; call symput('x', put(id, 1.)); run;
%if &x = 1 %then %do;
data b; set a; where id > 0; run;
%end;
"""

ESTATICO = "data b; set work.entrada; where id > 0; run;\n"


def test_un_paso_bajo_si_dinamico_requiere_script() -> None:
    resultado = translate_program("p", DINAMICO, [(1, "p")], "p.sas")
    assert resultado.error is None
    assert resultado.requiere_script >= 1
    assert resultado.pending_kinds["QDF-REQUIERE-SCRIPT"] == resultado.requiere_script


def test_un_programa_sin_control_no_deja_nada_fuera() -> None:
    resultado = translate_program("p", ESTATICO, [(1, "p")], "p.sas")
    assert resultado.error is None
    assert resultado.requiere_script == 0
