"""Validador estático del script Qlik."""

from __future__ import annotations

from sgm.ir.models import Evidence
from sgm.qlik.script.modelo import Programa, Seccion, Sentencia
from sgm.qlik.script.validar import validar_programa

EV = Evidence("p.sas", 1, 1, None)


def _validar(*textos: str) -> tuple[list[Sentencia], list]:
    programa = Programa("p", [Seccion("p", [Sentencia(t, EV) for t in textos])])
    hallazgos = validar_programa(programa)
    return programa.secciones[0].sentencias, hallazgos


def _codigos(sentencias: list[Sentencia]) -> list[str | None]:
    return [s.codigo for s in sentencias]


def test_un_script_bien_formado_pasa_sin_cambios() -> None:
    sentencias, hallazgos = _validar(
        "[a]:\nNoConcatenate\nLOAD *\nFROM [x.qvd] (qvd);",
        "[b]:\nNoConcatenate\nLOAD [id], Sum([m]) AS [t]\nRESIDENT [a]\nGROUP BY [id];",
        "DROP TABLE [a];",
        "STORE [b] INTO [o.qvd] (qvd);",
        "IF ($(n) > 0) THEN",
        "LET v = Peek('t', 0, 'b');",
        "END IF",
    )

    assert hallazgos == [] and all(s.estado == "soportado" for s in sentencias)


def test_falta_el_punto_y_coma() -> None:
    sentencias, _ = _validar("DROP TABLE [a]")

    assert _codigos(sentencias) == ["Q-VALIDACION-PUNTO-Y-COMA"]
    assert sentencias[0].estado == "pendiente"


def test_funcion_fuera_del_catalogo() -> None:
    sentencias, _ = _validar("[a]:\nNoConcatenate\nLOAD Inventada([x]) AS [y]\nFROM [x.qvd] (qvd);")

    assert _codigos(sentencias) == ["Q-VALIDACION-FUNCION"]


def test_tabla_inexistente_o_ya_descartada() -> None:
    sentencias, _ = _validar(
        "[a]:\nNoConcatenate\nLOAD *\nFROM [x.qvd] (qvd);",
        "DROP TABLE [a];",
        "[b]:\nNoConcatenate\nLOAD *\nRESIDENT [a];",
        "STORE [z] INTO [o.qvd] (qvd);",
    )

    assert _codigos(sentencias) == [None, None, "Q-VALIDACION-TABLA", "Q-VALIDACION-TABLA"]


def test_load_con_etiqueta_sin_noconcatenate() -> None:
    sentencias, _ = _validar("[a]:\nLOAD *\nFROM [x.qvd] (qvd);")

    assert _codigos(sentencias) == ["Q-VALIDACION-CONCATENACION"]


def test_bloques_sin_cerrar_o_sin_abrir() -> None:
    _, hallazgos = _validar("IF 1 = 1 THEN", "FOR i = 1 TO 3", "END IF", "NEXT i", "LOOP")

    assert {h.codigo for h in hallazgos} == {"Q-VALIDACION-BLOQUES"}
    assert len(hallazgos) >= 2


def test_los_comentarios_y_cadenas_no_cuentan() -> None:
    sentencias, hallazgos = _validar(
        "// Pendiente: X — drop table [nada]",
        "TRACE hecho; // otro comentario con [corchetes] y Funcion(",
        "SET v = 'DROP TABLE [no_existe]';",
    )

    assert hallazgos == [] and all(s.estado == "soportado" for s in sentencias)


def test_leer_una_tabla_de_un_paso_pendiente_deja_la_sentencia_parcial() -> None:
    programa = Programa(
        "p",
        [Seccion("p", [
            Sentencia("[b]:\nNoConcatenate\nLOAD *\nRESIDENT [_pendiente_op1];", EV),
            Sentencia("STORE [b] INTO [o.qvd] (qvd);", EV),
        ])],
        tablas_pendientes={"_pendiente_op1"},
    )

    hallazgos = validar_programa(programa)
    sentencias = programa.secciones[0].sentencias

    assert hallazgos == []
    assert [s.estado for s in sentencias] == ["parcial", "parcial"]
    assert _codigos(sentencias) == ["Q-ENTRADA-PENDIENTE", "Q-ENTRADA-PENDIENTE"]
