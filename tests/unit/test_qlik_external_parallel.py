from sgm.ingest.lote import Entry, translate_all


def test_parallel_batch_uses_external_files():
    source = "%include 'helpers.sas'; %build(work.input,work.output);"
    macro = "%macro build(src,dst); data &dst; set &src; run; %mend;"
    entries = [Entry(f"p{i}.sas", "", texto=source) for i in range(2)]
    results = translate_all(entries, None, workers=2,
                            external_files={"externo/helpers.sas": macro})
    assert all(r["error"] is None for r in results)
    assert all(any(c["dfw"] for c in r["componentes"]) for r in results)
