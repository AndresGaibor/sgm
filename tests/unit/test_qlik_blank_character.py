from sgm.qlik.dataflow.basic import _derive_nodes


def test_blank_character_with_explicit_length():
    params = {
        "assignments": [{"target": "estado", "expression": "''"}],
        "declared": {"estado": ["String", 40]},
    }
    nodes = _derive_nodes("op", params, [])
    assert nodes[0].kind == "Calculate fields"
    assert nodes[0].params["fields"][0]["expression"] == "''"


def test_blank_without_type_stays_pending():
    nodes = _derive_nodes("op", {"assignments": [{"target": "estado", "expression": "''"}]}, [])
    assert nodes[0].kind == "Pending:derive"


def test_conditional_text_update_preserves_previous_value():
    params = {
        "assignments": [{
            "target": "estado", "expression": "'SI'",
            "conditional": {"condition": "x = 1", "otherwise": "estado"},
        }],
        "declared": {"estado": ["String", 2]},
    }
    nodes = _derive_nodes("op", params, [])
    assert all(not node.kind.startswith("Pending:") for node in nodes)
    assert "If(" in str(nodes[0].params)
    assert "[estado]" in str(nodes[0].params)


def test_conditional_text_update_rejects_truncation():
    params = {
        "assignments": [{
            "target": "estado", "expression": "'LARGO'",
            "conditional": {"condition": "x = 1", "otherwise": "estado"},
        }],
        "declared": {"estado": ["String", 2]},
    }
    assert _derive_nodes("op", params, [])[0].kind == "Pending:derive"
