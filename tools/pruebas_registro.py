"""Plugin de pytest: registra corridas, fallos y errores de colección."""

from __future__ import annotations

import json
import os
from pathlib import Path


class Registro:
    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.fallidas: set[str] = set()
        self.corridas: set[str] = set()
        self.modulos_con_error: set[str] = set()

    def pytest_runtest_logreport(self, report) -> None:
        if report.failed:
            self.fallidas.add(report.nodeid)
        if report.when == "call":
            self.corridas.add(report.nodeid)

    def pytest_collectreport(self, report) -> None:
        if report.failed:
            self.modulos_con_error.add(report.nodeid.split("::")[0])

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        datos = {
            "estado": int(exitstatus),
            "fallidas": sorted(self.fallidas),
            "corridas": sorted(self.corridas),
            "modulos_con_error": sorted(self.modulos_con_error),
        }
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.ruta.with_name(f"{self.ruta.name}.{os.getpid()}.tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")
        temporal.replace(self.ruta)


def pytest_configure(config) -> None:
    ruta = os.environ.get("SGM_REGISTRO_PRUEBAS")
    if not ruta or hasattr(config, "workerinput"):
        return
    config.pluginmanager.register(Registro(Path(ruta)), "sgm-registro-pruebas")
