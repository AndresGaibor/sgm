"""El inventario cuenta estructuras sin publicar datos del proyecto CPF."""

from __future__ import annotations

import json

from tools.inventario_real import inventory_cpf_texts


def test_inventario_no_publica_nombres_de_cliente_ni_rutas() -> None:
    source = {
        "version": 2,
        "type": "job",
        "id": "root",
        "steps": [
            {
                "id": "step-code",
                "type": "code",
                "parameters": {
                    "code": (
                        "%include 'ACME_SECRETO/sas.sas'; "
                        "%macro definida(); %mend; %externa(ACME_SECRETO); "
                        "proc import datafile='ACME_SECRETO.csv' dbms=csv; run; "
                        "data work.salida; valor=put(x,date9.); otro=input(y,date9.); run;"
                    )
                },
            }
        ],
        "nodes": [],
        "ports": [],
        "connectors": [],
    }

    result = inventory_cpf_texts([json.dumps(source)], workers=1)
    serialised = json.dumps(result, ensure_ascii=False, sort_keys=True)

    assert "ACME_SECRETO" not in serialised
    assert result["proyectos_leidos"] == 1
    assert result["json_invalidos"] == 0
    assert result["nodos"]["tipos"] == {"code": 1}
    assert result["bloques"] == {"totales": 1, "unicos": 1}
    assert result["pasos"]["procs"]["import"] == 1
    assert result["macros_externas"] == {"distintas": 1, "conteos": [1]}
    assert result["includes"] == {"distintos": 1, "conteos": [1]}
    assert result["motores"]["dbms"] == {"csv": 1}
    assert result["formatos"]["put"]["estandar"] == 1
    assert result["formatos"]["input"]["estandar"] == 1
