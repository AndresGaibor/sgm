
import pytest

from sgm.compile import compile_project
from sgm.qlik.dataflow.libnames import explicit_libnames
from sgm.qlik.dataflow.project import translate_program


def _decisions(source):
    _, analysis = compile_project({"p": source})
    return explicit_libnames(analysis, "p")


def test_static_schema_resolves_source_without_fake_write():
    source = (
        "libname x impala dsn=MYDSN schema=ventas; "
        "data work.result; set x.clientes; where edad > 18; keep edad; run; "
        "libname x clear;"
    )
    assert _decisions(source) == {"x": {"motor": "impala", "base": "ventas"}}
    result = translate_program("p", source, [(1, "archivo")], "sas")
    assert result.error is None
    assert len(result.serializable) == 1
    assert result.serializable[0].kinds["Target"] == 1


@pytest.mark.parametrize("declaration", [
    "libname x impala dsn=MYDSN;",
    "libname x impala schema=&db;",
    "libname x impala schema=a; libname x impala schema=b;",
    "libname x oracle schema=a;",
    "libname x impala schema=a schema=b;",
])
def test_ambiguous_or_dynamic_schema_remains_pending(declaration):
    assert _decisions(declaration + " data work.a; set x.t; run;") == {}
