"""El expansor etiqueta cada paso con los bloques de control dinámico que lo rodean."""

from __future__ import annotations

from sgm.frontend.program import analyze_program


def _control(files: dict[str, str]) -> list[tuple[str, tuple]]:
    analysis = analyze_program(files)
    return [(type(i.item).__name__, i.control) for i in analysis.items]


def test_if_dinamico_marca_rama_then_y_else() -> None:
    sas = (
        "data _null_; call symput('x', '1'); run;\n"
        "%if &x = 1 %then %do; data a; set b; run; %end;\n"
        "%else %do; data c; set d; run; %end;\n"
        "data z; set a; run;\n"
    )
    items = _control({"p.sas": sas})
    ramas = [[(f.kind, f.rama) for f in control] for _, control in items]

    assert ramas[0] == []
    assert [("si", "then")] in ramas
    assert [("si", "else")] in ramas
    assert ramas[-1] == []


def test_do_con_limite_dinamico_marca_repetir_con_sus_datos() -> None:
    sas = (
        "data _null_; call symput('n', '3'); run;\n"
        "%do i = 1 %to &n;\n data t&i; set s; run;\n%end;\n"
    )
    items = _control({"p.sas": sas})
    marcados = [control for _, control in items if control]

    assert len(marcados) == 1
    frame = marcados[0][0]
    assert frame.kind == "repetir"
    assert frame.datos == ("i", "1", "&n", "1")


def test_if_estatico_no_deja_marca() -> None:
    sas = "%let x = 1;\n%if &x = 1 %then %do; data a; set b; run; %end;\n"

    assert all(not control for _, control in _control({"p.sas": sas}))
