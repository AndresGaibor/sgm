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


def test_output_incondicional_sobre_varios_destinos_carga_todas_las_filas() -> None:
    qvs = _qvs(
        "data work.s1 work.s2; set work.registros; output; cont = 1; run;\n"
    )

    assert "Pendiente" not in qvs
    assert "[s1]" in qvs and "[s2]" in qvs
    assert "WHERE" not in qvs
    assert qvs.count("RESIDENT [registros]") >= 2


def test_salida_declarada_y_no_escrita_se_guarda_vacia() -> None:
    qvs = _qvs(
        "data work.s1 work.s2; set work.registros; output work.s1; run;\n"
    )

    assert "[s2]:" in qvs and "WHERE 1 = 0" in qvs
    assert "STORE [s2] INTO [$(vRuta_WORK)/s2.qvd] (qvd);" in qvs
    assert "STORE [s1]" in qvs


def test_join_renombra_la_clave_de_la_derecha_aunque_la_izquierda_no_tenga_columnas() -> None:
    qvs = _qvs(
        "proc sql;\ncreate table work.k as select v.id_cliente as clave from lib.v v;\n"
        "create table work.r as select a.nombre from lib.clientes a "
        "inner join work.k b on a.id_cliente = b.clave;\nquit;\n"
    )

    assert "LOAD [clave] AS [id_cliente]" in qvs
    assert "INNER JOIN" in qvs
    assert "LOAD *\nRESIDENT [k]" not in qvs


def test_join_con_clave_renombrada_y_derecha_sin_columnas_carga_todo_y_renombra_la_clave() -> None:
    qvs = _qvs(
        "proc import datafile='x.csv' out=work.h dbms=csv replace; getnames=yes; run;\n"
        "proc sql;\ncreate table work.r as select a.nombre from lib.clientes a "
        "inner join work.h b on a.id_cliente = b.clave;\nquit;\n"
    )

    assert "INNER JOIN" in qvs
    assert "[clave] AS [id_cliente]" in qvs
    assert "Q-ESQUEMA-DESCONOCIDO" not in qvs


def test_let_con_str_se_expande_en_el_where_como_condicion_de_columnas() -> None:
    qvs = _qvs(
        "%let filtro=%str(estado = 'ACTIVO' and saldo > 100);\n"
        "proc sql; create table work.r as select id from lib.d where &filtro; quit;\n"
    )

    assert "([estado] = 'ACTIVO')" in qvs
    assert "LET filtro" not in qvs


def test_merge_de_tres_conjuntos_une_la_tercera_fuente_a_la_misma_tabla() -> None:
    qvs = _qvs(
        "data work.c; set lib.cafe; run;\n"
        "data work.s; set lib.snack; run;\n"
        "data work.v; set lib.vending; run;\n"
        "data work.consumo; merge work.c work.s work.v; by id; run;\n"
    )

    assert qvs.count("OUTER JOIN ([consumo])") == 2
    assert "OUTER JOIN ([consumo])\nLOAD *\nRESIDENT [LIB.vending]" in qvs


def test_comparacion_y_missing_como_valor_dan_1_o_0_y_no_el_menos_uno_de_qlik() -> None:
    qvs = _qvs(
        "data work.a; set lib.s; bajo = (saldo < 500); falta = missing(saldo); run;\n"
    )

    assert ", 1, 0) AS [bajo]" in next(ln for ln in qvs.splitlines() if "AS [bajo]" in ln)
    assert ", 1, 0) AS [falta]" in next(ln for ln in qvs.splitlines() if "AS [falta]" in ln)


def test_un_consumidor_de_un_paso_pendiente_queda_parcial_y_no_pendiente() -> None:
    sas = (
        "proc sql; create table work.a as select prxmatch('/a/', x) as y from lib.s; quit;\n"
        "proc sort data=work.a out=work.b; by y; run;\n"
    )
    analisis = analyze_program({"p.sas": sas})
    plan = compile_file(analisis, "p.sas", project_base(), perfil="qlik").plan
    programa = emitir_plan(plan, fuente=sas)

    estados = [(s.estado, s.codigo) for s in programa.sentencias() if s.evidencia is not None]

    assert ("pendiente", "Q-FUNCION-SIN-EQUIVALENTE") in estados
    assert ("parcial", "Q-ENTRADA-PENDIENTE") in estados
    assert not any(e == "pendiente" and c != "Q-FUNCION-SIN-EQUIVALENTE" for e, c in estados)


def test_let_con_funcion_de_macro_dentro_del_texto_concatena() -> None:
    qvs = _qvs("%let p = abcdef;\n%let t = grdtare_%substr(&p, 1, 3)_x;\n")

    assert "LET t = (('grdtare_' & Mid(" in qvs
    assert "P-MACRO-EXPR" not in qvs


def test_syslput_asigna_la_variable_y_las_macros_del_visor_no_quedan_pendientes() -> None:
    qvs = _qvs("%syslput v=1 / remote=s1;\n%web_open_table(work.a);\n")

    assert "SET v = 1;" in qvs
    assert "P-MACRO-EXTERNA" not in qvs


def test_datalines_por_lista_pasa_a_load_inline_parcial() -> None:
    sas = "data work.t;\ninput cod $ monto;\ndatalines;\nA 10\nB 20\n;\nrun;\n"
    analisis = analyze_program({"p.sas": sas})
    plan = compile_file(analisis, "p.sas", project_base(), perfil="qlik").plan
    programa = emitir_plan(plan, fuente=sas)

    inline = [s for s in programa.sentencias() if "INLINE" in s.texto]

    assert len(inline) == 1
    assert "LOAD * INLINE [\ncod, monto\nA, 10\nB, 20\n];" in inline[0].texto
    assert inline[0].estado == "parcial" and inline[0].codigo == "Q-DATALINES-INLINE"
