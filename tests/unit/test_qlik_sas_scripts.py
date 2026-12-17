"""Pruebas de candidatos locales SAS a Qlik Script."""

from sgm.qlik.dataflow.lag_sas import lag_node
from sgm.qlik.dataflow.merge_sas import merge_candidate, update_candidate
from sgm.qlik.dataflow.sort_sas import all_distinct_sort, duplicate_routes
from sgm.qlik.dataflow.substr_sas import substring_assignment


def test_lag_condicional_conserva_cola():
    node = lag_node(
        "n",
        {"reason": "lag", "target": "prev", "expression": "LAG(x)", "condition": "x > 0"},
        [],
        ["src"],
    )
    assert "If([x] > 0, [x], Peek('SGM_QUEUE_VALUE'))" in node.params["script"]
    assert (
        lag_node("n", {"reason": "lag", "target": "p", "expression": "lag2(x)"}, [], ["s"]) is None
    )


def test_merge_separa_campos_y_rechaza_clave_multiple():
    params = {"by": ["id"], "sources": ["a", "b"], "join_type": "full", "in_flags": ["ina", "inb"]}
    node = merge_candidate("m", params, [], ["a", "b"])
    assert "SGM_SEQ" in node.params["script"]
    assert "as [ina]" in node.params["script"]
    assert "SGM_M_m_C1_" in node.params["script"]
    assert merge_candidate("m", {**params, "by": ["id", "x"]}, [], ["a", "b"]) is None


def test_update_y_salidas_duplicadas():
    node = update_candidate(
        "u",
        {"modo": "update", "updatemode": False, "by": ["id"], "sources": ["a", "b"]},
        [],
        ["a", "b"],
    )
    assert "Outer Join" in node.params["script"]
    assert update_candidate("u", {"modo": "update", "updatemode": True}, [], ["a", "b"]) is None
    routes = duplicate_routes(
        "d",
        {"by": ["id"], "keep": "first", "outputs": ["u"], "duplicate_outputs": ["d"]},
        [],
        ["s"],
    )
    assert set(routes.outputs) == {"u", "d"}
    assert any(edge.src_port == "OPTIONAL_1" for edge in routes.edges)
    assert all_distinct_sort("s", {"by": ["_all_"]}, [], ["a"]) is not None


def test_substr_requiere_ancho_declarado():
    expr = "substrn(x,1,2-1) || substrn('XY' || repeat(' ',3),1,3) || substr(x,2+3)"
    assert substring_assignment("x", expr, {"x": ["String", 6]}) == (
        "Left([x], 1) & 'XY ' & Mid([x], 5)"
    )
    assert substring_assignment("x", expr, {}) is None
