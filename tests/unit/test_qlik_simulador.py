"""Pruebas del simulador de scripts Qlik (oráculo del anillo B, sin Qlik)."""

from __future__ import annotations

from pathlib import Path

import pytest

from sgm.qlik.script.simulador import SimuladorNoSoporta, simular

CABECERA = "SET ErrorMode = 1;\n$(Must_Include=lib://sgm_config/entorno.qvs);\n"
CLIENTES = "id,ciudad,saldo\n1,Madrid,1000\n2,Monte Verde,999\n4,Sevilla,1500\n5,Madrid,1500\n"


def _correr(tmp_path: Path, script: str, archivos: dict[str, str] | None = None):
    entradas = tmp_path / "entradas"
    salidas = tmp_path / "salidas"
    entradas.mkdir(exist_ok=True)
    salidas.mkdir(exist_ok=True)
    for nombre, texto in (archivos or {}).items():
        (entradas / nombre).write_text(texto, encoding="utf-8")
    return simular(CABECERA + script, entradas, salidas)


def _carga(tabla: str) -> str:
    return (
        f"[{tabla}]:\nNoConcatenate\nLOAD *\n"
        f"FROM [$(vRuta_ARCHIVOS)/{tabla}.csv] (txt, utf8, embedded labels, delimiter is ',', msq);\n"
    )


def _guardar(tabla: str, nombre: str) -> str:
    return f"STORE [{tabla}] INTO [$(vRuta_WORK)/{nombre}.csv] (txt, delimiter is ',');\n"


def test_load_csv_conserva_celda_vacia_como_texto_y_store_txt_y_qvd(tmp_path):
    csv = "id,ciudad,saldo\n1,Madrid,1000\n3,Madrid,\n"
    script = (
        _carga("clientes")
        + _guardar("clientes", "salida")
        + "STORE [clientes] INTO [$(vRuta_WORK)/q.qvd] (qvd);\n"
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": csv})

    assert resultado["salida"].columnas == ("id", "ciudad", "saldo")
    assert resultado["salida"].filas == [("1", "Madrid", "1000"), ("3", "Madrid", "")]
    assert (tmp_path / "salidas" / "salida.csv").read_text(encoding="utf-8").splitlines()[0] == (
        "id,ciudad,saldo"
    )
    assert resultado["q"].filas == resultado["salida"].filas


def test_where_compara_saldo_numerico_no_como_texto(tmp_path):
    script = (
        _carga("clientes")
        + "[f]:\nNoConcatenate\nLOAD *\nRESIDENT [clientes]\nWHERE ([saldo] >= 1000);\n"
        + _guardar("f", "f")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert [fila[0] for fila in resultado["f"].filas] == ["1", "4", "5"]


def test_where_combina_and_or_con_igualdad_de_texto(tmp_path):
    script = (
        _carga("clientes")
        + "[f]:\nNoConcatenate\nLOAD *\nRESIDENT [clientes]\n"
        + "WHERE (([ciudad] = 'Madrid') and ([saldo] >= 1200)) or ([ciudad] = 'Sevilla');\n"
        + _guardar("f", "f")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert [fila[0] for fila in resultado["f"].filas] == ["4", "5"]


def test_proyeccion_con_as_y_expresion_calculada(tmp_path):
    script = (
        _carga("clientes")
        + "[p]:\nNoConcatenate\nLOAD [id] AS [codigo], [saldo] * 2 AS [doble]\nRESIDENT [clientes];\n"
        + _guardar("p", "p")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert resultado["p"].columnas == ("codigo", "doble")
    assert resultado["p"].filas == [("1", "2000"), ("2", "1998"), ("4", "3000"), ("5", "3000")]


def test_group_by_con_sum_1_cuenta_filas_y_sum_suma_valores(tmp_path):
    script = (
        _carga("clientes")
        + "[g]:\nNoConcatenate\nLOAD [ciudad] AS [ciudad], Sum(1) AS [n], Sum([saldo]) AS [total]\n"
        + "RESIDENT [clientes]\nGROUP BY [ciudad];\n"
        + _guardar("g", "g")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert set(resultado["g"].filas) == {
        ("Madrid", "2", "2500"),
        ("Monte Verde", "1", "999"),
        ("Sevilla", "1", "1500"),
    }


def test_order_by_ordena_por_campo_de_texto(tmp_path):
    script = (
        _carga("clientes")
        + "[o]:\nNoConcatenate\nLOAD *\nRESIDENT [clientes]\nORDER BY [ciudad];\n"
        + _guardar("o", "o")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert [fila[1] for fila in resultado["o"].filas] == [
        "Madrid",
        "Madrid",
        "Monte Verde",
        "Sevilla",
    ]


def test_load_distinct_conserva_primera_aparicion(tmp_path):
    script = (
        _carga("clientes")
        + "[d]:\nNoConcatenate\nLOAD DISTINCT [ciudad]\nRESIDENT [clientes];\n"
        + _guardar("d", "d")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert resultado["d"].filas == [("Madrid",), ("Monte Verde",), ("Sevilla",)]


@pytest.mark.parametrize(
    ("prefijo", "esperado"),
    [
        ("", {("1", "Ana", None), ("2", "Luis", "100"), ("3", None, "50")}),
        ("LEFT ", {("1", "Ana", None), ("2", "Luis", "100")}),
        ("RIGHT ", {("2", "Luis", "100"), ("3", None, "50")}),
        ("INNER ", {("2", "Luis", "100")}),
    ],
)
def test_join_tipos_y_outer_por_defecto(tmp_path, prefijo, esperado):
    clientes = "id,nombre\n1,Ana\n2,Luis\n"
    ventas = "id,importe\n2,100\n3,50\n"
    script = (
        _carga("clientes")
        + _carga("ventas")
        + "[cv]:\nNoConcatenate\nLOAD [id], [nombre] RESIDENT [clientes];\n"
        + f"{prefijo}JOIN ([cv])\nLOAD [id], [importe] RESIDENT [ventas];\n"
        + _guardar("cv", "cv")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": clientes, "ventas.csv": ventas})

    assert resultado["cv"].columnas == ("id", "nombre", "importe")
    assert set(resultado["cv"].filas) == esperado


def test_concatenate_alinea_columnas_por_nombre(tmp_path):
    script = (
        _carga("a")
        + "Concatenate ([a])\nLOAD *\nFROM [$(vRuta_ARCHIVOS)/b.csv] "
        + "(txt, utf8, embedded labels, delimiter is ',', msq);\n"
        + _guardar("a", "a")
    )

    resultado = _correr(
        tmp_path, script, {"a.csv": "id,x\n1,a\n", "b.csv": "x,id\nb,2\n"}
    )

    assert resultado["a"].columnas == ("id", "x")
    assert resultado["a"].filas == [("1", "a"), ("2", "b")]


def test_drop_table_y_referencia_posterior_falla_explicitamente(tmp_path):
    script = (
        _carga("clientes")
        + "DROP TABLE [clientes];\n"
        + "[f]:\nNoConcatenate\nLOAD *\nRESIDENT [clientes];\n"
    )

    with pytest.raises(SimuladorNoSoporta):
        _correr(tmp_path, script, {"clientes.csv": CLIENTES})


def test_set_let_y_expansion_de_variables_en_where(tmp_path):
    script = (
        "SET umbral = 1000;\nLET total = 2 + 3;\n"
        + _carga("clientes")
        + "[f]:\nNoConcatenate\nLOAD *\nRESIDENT [clientes]\n"
        + "WHERE ([saldo] >= $(umbral)) and ([id] <> $(total));\n"
        + _guardar("f", "f")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert [fila[0] for fila in resultado["f"].filas] == ["1", "4"]


def test_for_suma_y_if_elige_rama(tmp_path):
    script = (
        "LET n = 0;\n"
        + "FOR i = 1 TO 3;\nLET n = $(n) + $(i);\nNEXT i;\n"
        + _carga("clientes")
        + "IF $(n) = 6 THEN\n    [r]:\n    NoConcatenate\n    LOAD * RESIDENT [clientes];\n"
        + "ELSE\n    [r]:\n    NoConcatenate\n    LOAD * RESIDENT [clientes] WHERE 0 = 1;\n"
        + "END IF;\n"
        + _guardar("r", "r")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert len(resultado["r"].filas) == 4


def test_peek_y_no_of_rows_en_let_y_load(tmp_path):
    script = (
        _carga("clientes")
        + "LET primero = Peek('ciudad', 0, 'clientes');\n"
        + "LET tercero = Peek('ciudad', 2, 'clientes');\n"
        + "LET total = NoOfRows('clientes');\n"
        + "[r]:\nNoConcatenate\nLOAD '$(primero)' AS [p], '$(tercero)' AS [t], $(total) AS [n]\n"
        + "RESIDENT [clientes];\n"
        + _guardar("r", "r")
    )

    resultado = _correr(tmp_path, script, {"clientes.csv": CLIENTES})

    assert set(resultado["r"].filas) == {("Madrid", "Sevilla", "4")}
    assert len(resultado["r"].filas) == 4


def test_celda_vacia_no_es_null_en_where(tmp_path):
    csv = "id,x\n1,\n2,a\n"
    script = (
        _carga("t")
        + "[e]:\nNoConcatenate\nLOAD [id] RESIDENT [t] WHERE Len(Trim([x])) = 0;\n"
        + _guardar("e", "e")
        + "[n]:\nNoConcatenate\nLOAD [id] RESIDENT [t] WHERE IsNull([x]);\n"
        + _guardar("n", "n")
    )

    resultado = _correr(tmp_path, script, {"t.csv": csv})

    assert resultado["e"].filas == [("1",)]
    assert resultado["n"].filas == []


@pytest.mark.parametrize(
    "script",
    [
        "// Pendiente: P-MACRO-EXTERNA — falta la macro\nLET a = 1;\n",
        "SQL SELECT 1 !EXECUTE_NON_SELECT_QUERY;\n",
        "$(Must_Include=lib://otro/x.qvs);\n",
        "EXIT SCRIPT;\n",
    ],
)
def test_construccion_no_soportada_lanza_error(tmp_path, script):
    with pytest.raises(SimuladorNoSoporta):
        _correr(tmp_path, script)

FUNCIONES_NUEVAS = [
    ("round(1250, 100)", "1300"),
    ("round(1.26, 0.1)", "1.3"),
    ("ceil(3, 5, 2)", "7"),
    ("floor(7, 5, 2)", "7"),
    ("mod(-7, 3)", "2"),
    ("sign(-4)", "-1"),
    ("fabs(-4)", "4"),
    ("replace('aXbX', 'X', '-')", "a-b-"),
    ("repeat('ab', 3)", "ababab"),
    ("purgechar('a1b2', '12')", "ab"),
    ("capitalize('hola MUNDO')", "Hola Mundo"),
    ("index('abcabc', 'c', 2)", "6"),
    ("index('abc', 'z')", "0"),
    ("subfield('a;b;c', ';', 2)", "b"),
    ("match('b', 'a', 'b')", "2"),
    ("wildmatch('Hola', 'h*')", "1"),
    ("rangesum(1, 'x', 3)", "4"),
    ("rangemax(1, 7, 3)", "7"),
    ("year(makedate(2020, 1, 1))", "2020"),
    ("day(monthend(makedate(2020, 2, 10)))", "29"),
    ("day(addmonths(makedate(2020, 1, 31), 1))", "29"),
    ("month(monthstart(makedate(2020, 2, 10), 1))", "3"),
    ("day(monthend(makedate(2020, 2, 10), -1))", "31"),
]


@pytest.mark.parametrize(("expresion", "esperado"), FUNCIONES_NUEVAS)
def test_funcion_nueva_devuelve_valor_documentado(tmp_path, expresion, esperado):
    script = (
        _carga("base")
        + f"[t]:\nNoConcatenate\nLOAD {expresion} AS [r]\nRESIDENT [base];\n"
        + _guardar("t", "t")
    )

    resultado = _correr(tmp_path, script, {"base.csv": "x\n1\n"})

    assert resultado["t"].filas == [(esperado,)]
