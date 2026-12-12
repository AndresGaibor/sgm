"""Emisor de script Qlik: de un programa SAS sintético a sentencias `.qvs`."""

from __future__ import annotations

from sgm.compile import compile_file, project_base
from sgm.frontend.program import analyze_program
from sgm.qlik.script import datos
from sgm.qlik.script.emisor import emitir_plan
from sgm.qlik.script.escritor import escribir_script


def _qvs(sas: str, nombre: str = "p.sas") -> str:
    analisis = analyze_program({nombre: sas})
    plan = compile_file(analisis, nombre, project_base(), perfil="qlik").plan
    return escribir_script(emitir_plan(plan, fuente=sas))


def test_group_by_con_noconcatenate_store_y_comentarios_de_origen() -> None:
    qvs = _qvs(
        "proc sql;\ncreate table work.t as select ciudad, sum(saldo) as total "
        "from lib.c group by ciudad order by total desc;\nquit;\n"
        "proc export data=work.t outfile='/x/t.csv' dbms=csv replace; run;\n"
    )

    assert "NoConcatenate" in qvs
    assert "Sum([saldo]) AS [total]" in qvs and "GROUP BY [ciudad]" in qvs
    assert "ORDER BY [total] DESC" in qvs
    assert "STORE [t] INTO [$(vRuta_ARCHIVOS)/t.csv] (txt, delimiter is ',');" in qvs
    assert "// SAS p.sas:" in qvs
    assert qvs.startswith("///$tab p\n")


def test_el_execute_by_conserva_el_sql_y_pide_non_select() -> None:
    qvs = _qvs(
        "proc sql;\nconnect to impala (user=u);\n"
        "execute (insert into t select * from s where d = '&fecha') by impala;\n"
        "disconnect from impala;\nquit;\n"
    )

    assert "LIB CONNECT TO '$(vConexion_IMPALA)';" in qvs
    assert "SQL insert into t select * from s where d = '$(fecha)' !EXECUTE_NON_SELECT_QUERY;" in qvs


def test_una_fuente_leida_dos_veces_se_carga_una_sola_vez_y_se_libera_al_final() -> None:
    qvs = _qvs(
        "data work.a; set lib.s; x = 1; run;\ndata work.b; set lib.s; y = 2; run;\n"
    )

    assert qvs.count("FROM [$(vRuta_LIB)/s.qvd] (qvd);") == 1
    assert qvs.count("DROP TABLE [LIB.s];") == 1
    assert qvs.index("DROP TABLE [LIB.s];") > qvs.index("AS [y]")


def test_if_else_de_un_data_step_es_if_de_qlik() -> None:
    qvs = _qvs(
        "data work.b; set lib.a; if total > 100 then g = 1; else g = 0; run;\n"
    )

    assert "If(([total] > 100), 1, 0) AS [g]" in qvs or "If(" in qvs


def test_por_grupo_usa_rowno_previous_y_peek() -> None:
    qvs = _qvs(
        "data work.r; set lib.a; by id; retain acum 0; if first.id then acum = 0; "
        "acum + y; run;\n"
    )

    assert "ORDER BY [id]" in qvs
    assert "RowNo() = 1 or [id] <> Previous([id])" in qvs
    assert "RangeSum(" in qvs and "Peek('acum')" in qvs


def test_last_se_calcula_en_una_pasada_inversa() -> None:
    qvs = _qvs("data work.q; set lib.a; by id; if last.id; run;\n")

    assert "ORDER BY [id] DESC" in qvs and "[_last_id]" in qvs
    assert "WHERE ([_last_id])" in qvs


def test_transpose_largo_a_ancho_usa_generic_y_ancho_a_largo_crosstable() -> None:
    ancho = _qvs("proc transpose data=lib.a out=work.w; by id; id mes; var valor; run;\n")
    largo = _qvs("proc transpose data=lib.a out=work.l name=v; by id; var a b; run;\n")

    assert "Generic" in ancho and "FOR i = NoOfTables() - 1 TO 0 STEP -1" in ancho
    assert "CrossTable([v], [COL1], 1)" in largo


def test_lo_que_no_tiene_equivalente_deja_pendiente_y_el_sas_comentado() -> None:
    qvs = _qvs("data work.x; set lib.a; y = prxmatch('/a*/', z); run;\n")

    assert "// Pendiente: Q-FUNCION-SIN-EQUIVALENTE" in qvs
    assert "prxmatch" in qvs.split("/*")[-1]


def test_el_cierre_de_comentario_en_el_sas_se_escapa() -> None:
    from sgm.ir.models import Evidence
    from sgm.qlik.script.escritor import formatear
    from sgm.qlik.script.modelo import Sentencia

    texto = formatear(Sentencia("// Pendiente: X — y", Evidence("p.sas", 1, 1, None),
                                "pendiente", "X", "y", "a */ b"))

    assert "a * / b" in texto and texto.count("*/") == 1


def test_una_falla_interna_de_un_operador_no_tumba_el_script(monkeypatch) -> None:
    def falla(op, ctx):
        raise RuntimeError("roto")

    monkeypatch.setattr(datos.datos_transformar, "filtrar", falla)
    monkeypatch.setitem(datos._REGLAS, "filter", falla)

    qvs = _qvs("data work.b; set lib.a; where x > 1; run;\n")

    assert "Q-ERROR-INTERNO" in qvs and "RuntimeError" in qvs


def test_misma_entrada_mismos_bytes() -> None:
    sas = "proc sql;\ncreate table work.t as select a from lib.s where a > 1;\nquit;\n"

    assert _qvs(sas) == _qvs(sas)
