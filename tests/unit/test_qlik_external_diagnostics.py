from sgm.ingest.lote import Entry, summarize, translate_all
from sgm.qlik.dataflow.project import translate_program


def test_unknown_macro_is_reported_without_arguments():
    result = translate_program("p.sas", "%unknown(secret);", [(1, "archivo")], "sas")
    assert result.unresolved_macros == ["unknown"]


def test_missing_include_is_reported():
    result = translate_program("p.sas", "%include '/local/missing.sas';", [(1, "archivo")], "sas")
    assert result.external_requirements == ["missing.sas"]


def test_incomplete_project_is_not_reported_complete():
    source = "data work.out; set work.input; run; %unknown(secret);"
    rows = translate_all([Entry("p.sas", "", texto=source)], None)
    assert rows[0]["macros_sin_definicion"] == ["unknown"]
    states = summarize(rows)["estados"]
    assert states["requiere_revision"] == 1
    assert "completo" not in states
