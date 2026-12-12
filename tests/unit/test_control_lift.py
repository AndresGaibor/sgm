"""El árbol ControlIR de programas sintéticos."""

from __future__ import annotations

from sgm.compile import compile_project
from sgm.control.modelo import (
    Abortar,
    AsignarVar,
    Bin,
    Bloque,
    Lit,
    Llamar,
    PasoDatos,
    Pendiente,
    Repetir,
    Si,
    SqlMotor,
    Var,
    VarDesdeDatos,
)


def _control(sas: str) -> Bloque:
    compiled, _ = compile_project({"p.sas": sas})
    control = compiled["p.sas"].plan.control
    assert control is not None
    return control


def test_if_dinamico_da_si_con_su_paso_de_datos() -> None:
    sas = (
        "data r; set b; call symput('x', v); run;\n"
        "%if &x = 1 %then %do; data a; set b; run; %end;\n"
    )
    cuerpo = _control(sas).cuerpo
    si = next(n for n in cuerpo if isinstance(n, Si))

    assert isinstance(cuerpo[0], PasoDatos)
    assert isinstance(cuerpo[1], VarDesdeDatos) and cuerpo[1].nombre == "x"
    assert cuerpo[1].modo == "ultima" and cuerpo[1].columna == "v"
    assert isinstance(si.cond, Bin) and si.cond.op == "="
    assert isinstance(si.cond.left, Var) and si.cond.left.name == "x"
    assert isinstance(si.cond.right, Lit) and si.cond.right.value == 1
    assert isinstance(si.entonces.cuerpo[0], PasoDatos) and si.sino is None


def test_do_dinamico_da_repetir_con_un_solo_cuerpo() -> None:
    sas = (
        "data r; set b; call symput('n', v); run;\n"
        "%do i = 1 %to &n; data t&i; set s; run; %end;\n"
    )
    repetir = next(n for n in _control(sas).cuerpo if isinstance(n, Repetir))

    assert repetir.var == "i"
    assert isinstance(repetir.hasta, Var) and repetir.hasta.name == "n"
    assert len(repetir.cuerpo.cuerpo) == 1
    assert isinstance(repetir.cuerpo.cuerpo[0], PasoDatos)


def test_select_into_da_paso_y_var_desde_datos() -> None:
    sas = "proc sql noprint; select count(*) into :n from t; quit;\n"
    nodos = _control(sas).cuerpo

    assert isinstance(nodos[0], PasoDatos)
    assert isinstance(nodos[1], VarDesdeDatos)
    assert (nodos[1].nombre, nodos[1].modo, nodos[1].separador) == ("n", "primera", None)


def test_select_into_con_separador_es_lista() -> None:
    sas = "proc sql noprint; select a into :l separated by ',' from t; quit;\n"
    nodo = next(n for n in _control(sas).cuerpo if isinstance(n, VarDesdeDatos))

    assert (nodo.modo, nodo.separador) == ("lista", ",")


def test_execute_by_conserva_la_referencia_en_la_plantilla() -> None:
    sas = (
        "proc sql;\nconnect to impala (user=u);\n"
        "execute (create table x as select * from y where f = '&fecha') by impala;\n"
        "disconnect from impala;\nquit;\n"
    )
    motor = next(n for n in _control(sas).cuerpo if isinstance(n, SqlMotor))

    assert motor.devuelve_filas is False
    assert any(isinstance(p, Var) and p.name == "fecha" for p in motor.sql.partes)


def test_let_macro_externa_y_abort() -> None:
    sas = "%let a = 5;\n%externa(x=1);\n%abort;\n"
    nodos = _control(sas).cuerpo

    assert isinstance(nodos[0], AsignarVar) and nodos[0].nombre == "a"
    llamada = next(n for n in nodos if isinstance(n, Llamar))
    assert llamada.rutina == "externa" and llamada.definida is False
    assert any(isinstance(n, (Abortar, Pendiente)) for n in nodos)
