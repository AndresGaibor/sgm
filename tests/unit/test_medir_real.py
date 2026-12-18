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


def _preparar(monkeypatch, tmp_path, huella="h1"):
    import tools.medir_real as mr

    llamadas: list[str] = []

    def falso(text, destino, name):
        llamadas.append(name)
        return {
            "origen": 1, "traducido": 1, "parcial": 0, "pendiente": 0,
            "pendiente_codigos": {}, "errores": {}, "conservacion": True, "nombre": name,
        }

    monkeypatch.setattr(mr, "_project_metric", falso)
    monkeypatch.setattr(mr, "_huella_destino", lambda destino: huella)
    entradas = tmp_path / "in"
    entradas.mkdir(exist_ok=True)
    (entradas / "a.sas").write_text("data a; run;")
    (entradas / "b.sas").write_text("data b; run;")
    return mr, llamadas, entradas


def test_medir_real_reutiliza_medidas_por_proyecto(monkeypatch, tmp_path) -> None:
    mr, llamadas, entradas = _preparar(monkeypatch, tmp_path)
    cache = tmp_path / "cache"

    def correr(salida, *extra, huella=None):
        if huella:
            monkeypatch.setattr(mr, "_huella_destino", lambda d: huella)
        mr.main([str(entradas), "--destino", "talend", "--salida", str(tmp_path / salida),
                 "--cache-dir", str(cache), *extra])
        return (tmp_path / salida).read_text(encoding="utf-8")

    uno = correr("1.json")
    dos = correr("2.json")
    assert len(llamadas) == 2 and uno == dos
    correr("3.json", "--sin-cache")
    assert len(llamadas) == 4
    correr("4.json", huella="h2")
    assert len(llamadas) == 6


def test_qlik_mixto_conserva_el_origen_y_cuenta_estados() -> None:
    programa = "\n".join(
        ["data work.w1; set lib.s; x = 1; run;"]
        + [f"data work.w{n}; set work.w{n - 1}; x = {n}; run;" for n in range(2, 8)]
    )

    resultado = medir_textos([programa], "qlik-mixto")

    totales = resultado["totales"]
    assert resultado["errores"] == {}
    assert totales["origen"] == totales["traducido"] + totales["parcial"] + totales["pendiente"]
    assert totales["procesadores_max"] <= 15
