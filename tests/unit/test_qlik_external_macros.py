from sgm.ingest.lote import Entry, translate_all
from sgm.qlik.dataflow.project import translate_program


def test_external_macro_is_used_in_dataflow():
    source = "%include 'helpers.sas'; %build(work.input,work.output);"
    macro = "%macro build(src,dst); data &dst; set &src; run; %mend;"
    result = translate_program("p.sas", source, [(1, "archivo")], "sas",
                               {"externo/helpers.sas": macro})
    assert not result.error
    assert len(result.serializable) == 1
    assert result.serializable[0].kinds["Target"] == 1


def test_batch_passes_external_macros():
    source = "%include 'helpers.sas'; %build(work.input,work.output);"
    macro = "%macro build(src,dst); data &dst; set &src; run; %mend;"
    results = translate_all([Entry("p.sas", "", texto=source)], None,
                            external_files={"externo/helpers.sas": macro})
    assert results[0]["error"] is None
    assert any(c["dfw"] for c in results[0]["componentes"])
