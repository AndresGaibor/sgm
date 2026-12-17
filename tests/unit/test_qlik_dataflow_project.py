import json
import zipfile

from typer.testing import CliRunner

from sgm.cli import app
from sgm.ingest.lote import discover, summarize, translate_all, write_report
from sgm.qlik.dataflow.project import translate_cpf_text

_CHAIN = "proc sql; create table work.out as select b, a as renamed from work.src; quit;"
_UNKNOWN = (
    "proc sql; create table work.agg as select ciudad, sum(total + 1) as ventas "
    "from work.v group by ciudad; quit;"
)


def _cpf(*codes: str, kind: str = "code") -> str:
    return json.dumps(
        {
            "version": 2,
            "type": "job",
            "id": "root",
            "steps": [
                {"id": f"s{i}", "type": kind, "parameters": {"code": code}}
                for i, code in enumerate(codes)
            ],
            "ports": [],
            "connectors": [],
        }
    )


def test_serializable_chain_gets_a_dfw_and_a_failed_one_keeps_its_reason():
    result = translate_cpf_text("p", _cpf(_CHAIN, _UNKNOWN, kind="task"))

    ok = result.serializable
    failed = [c for c in result.components if c.data and not c.serializable]
    assert len(ok) == 1 and ok[0].kinds["Target"] == 1
    assert ok[0].document["dataflow"]["graph"]["edges"]
    assert len(failed) == 1 and "Pending:aggregate" in failed[0].kinds
    assert "no se emite un nodo pendiente" in failed[0].reason


def test_isolated_control_statements_are_not_data_components():
    result = translate_cpf_text("p", _cpf("%let x = 1;\noptions nocenter;\n" + _CHAIN))

    assert [c.data for c in result.components].count(False) >= 1
    assert sum(c.data for c in result.components) == 1


def test_component_lines_point_to_its_block_of_the_flow():
    result = translate_cpf_text("p", _cpf("%let x = 1;", _CHAIN))

    chain = next(c for c in result.components if c.serializable)
    assert chain.block == "s1"
    assert chain.line_start == 3


def test_cpf_with_plain_sas_text_is_translated_as_a_program():
    result = translate_cpf_text("p", _CHAIN)

    assert result.origin == "sas"
    assert len(result.serializable) == 1


def test_unreadable_documents_degrade_to_an_error_without_raising():
    truncated = translate_cpf_text("p", _cpf(_CHAIN)[:-30])
    empty = translate_cpf_text("p", _cpf("   "))

    assert truncated.origin == "invalido" and "JSON" in truncated.error
    assert empty.error == "sin bloques de código"


def test_impala_passthrough_query_is_translated_like_native_sql():
    code = (
        "proc sql;\nconnect to impala (dsn=x);\n"
        "execute (drop table if exists w.o purge) by impala;\n"
        "execute (create table w.o stored as parquet as select b, a as r from w.s) by impala;\n"
        "quit;"
    )

    result = translate_cpf_text("p", _cpf(code))

    assert len(result.serializable) == 1


def _zip_with_projects(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("u/ok.cpf", _cpf(_CHAIN))
        archive.writestr("u/mixed.cpf", _cpf(_CHAIN, _UNKNOWN))
        archive.writestr("u/bad.cpf", "{")
        archive.writestr("u/readme.txt", "ignored")


def test_batch_over_a_zip_writes_dfw_files_and_summarizes_states(tmp_path):
    archive = tmp_path / "Proyectos.zip"
    _zip_with_projects(archive)
    out = tmp_path / "out"

    entries = discover([archive])
    results = translate_all(entries, out, workers=1)
    report = write_report(results, out)

    assert [e.name for e in entries] == [
        "Proyectos/u/bad.cpf",
        "Proyectos/u/mixed.cpf",
        "Proyectos/u/ok.cpf",
    ]
    summary = summarize(results)
    assert summary["estados"] == {"con_error": 1, "parcial": 1, "completo": 1}
    assert summary["componentes_con_datos"] == 3
    assert summary["componentes_con_dfw"] == 2
    written = sorted(out.rglob("*.dfw"))
    assert len(written) == 2
    assert json.loads(written[0].read_text(encoding="utf-8"))["dataflow"]["graph"]["nodes"]
    assert "Proyectos: 3" in report.read_text(encoding="utf-8")


def test_cli_exit_code_is_zero_even_when_a_project_is_unreadable(tmp_path):
    archive = tmp_path / "P.zip"
    _zip_with_projects(archive)

    result = CliRunner().invoke(
        app, ["migrar", str(archive), "--destino", "qlik-dataflow", "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 0, result.output
    assert "2/3 componentes con datos tienen .dfw" in result.output


def test_sql_that_the_tokenizer_rejects_becomes_a_gap_not_a_project_error():
    code = "proc sql; create table work.o as select 'sin cerrar from work.s; quit;"

    result = translate_cpf_text("p", _cpf(code, _CHAIN))

    assert result.error is None
    assert len(result.serializable) == 1
