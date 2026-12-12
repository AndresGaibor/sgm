"""La métrica de traducción conserva todo el peso de las sentencias de origen."""

from __future__ import annotations

from tools.medir_real import _error_type, medir_textos


def test_error_de_compilacion_conserva_su_tipo() -> None:
    assert _error_type("ValueError: detalle interno") == "ValueError"


def test_medir_textos_qlik_dataflow_conserva_las_sentencias() -> None:
    source = "data work.salida; valor = 1; run;"

    result = medir_textos([source], destino="qlik-dataflow")

    assert result["proyectos"] == 1
    project = result["proyectos_detalle"][0]
    assert project["origen"] == project["traducido"] + project["parcial"] + project["pendiente"]
    assert project["errores"] == {}
    assert project["conservacion"] is True

def test_medir_textos_talend_conserva_las_sentencias() -> None:
    source = "data work.salida; valor = 1; run;"

    result = medir_textos([source], destino="talend")

    assert result["proyectos"] == 1
    project = result["proyectos_detalle"][0]
    assert project["origen"] == project["traducido"] + project["parcial"] + project["pendiente"]
    assert project["errores"] == {}
    assert project["conservacion"] is True


def test_qlik_script_conserva_el_origen_y_cuenta_estados() -> None:
    programa = "data work.a; set lib.s; x = 1; run;\nproc sql; create table work.b as select * from work.a; quit;\n"

    resultado = medir_textos([programa], "qlik-script")

    totales = resultado["totales"]
    assert resultado["errores_conservacion"] == 0 and resultado["errores"] == {}
    assert totales["origen"] == totales["traducido"] + totales["parcial"] + totales["pendiente"]
