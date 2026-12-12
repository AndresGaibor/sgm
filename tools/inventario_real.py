"""Inventario reproducible y saneado de proyectos CPF, sin nombres de cliente."""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

try:
    from tools.inventario_real_resultado import inventory_cpf_texts
except ModuleNotFoundError:  # ejecución directa: `python tools/inventario_real.py`
    from inventario_real_resultado import inventory_cpf_texts


def _read_inputs(inputs: list[Path]) -> tuple[list[str], int]:
    texts: list[str] = []
    unreadable = 0
    for source in inputs:
        candidates = [source]
        if source.is_dir():
            candidates = sorted(source.rglob("*.cpf")) + sorted(source.rglob("*.zip"))
        for candidate in candidates:
            if candidate.suffix.lower() == ".zip":
                unreadable += _read_zip(candidate, texts)
            elif candidate.is_file() and candidate.suffix.lower() == ".cpf":
                try:
                    texts.append(candidate.read_text(encoding="utf-8-sig"))
                except OSError:
                    unreadable += 1
    return texts, unreadable


def _read_zip(path: Path, texts: list[str]) -> int:
    try:
        with zipfile.ZipFile(path) as archive:
            members = [
                info
                for info in archive.infolist()
                if info.filename.lower().endswith(".cpf") and not info.is_dir()
            ]
            for info in sorted(members, key=lambda item: item.filename):
                try:
                    texts.append(archive.read(info).decode("utf-8-sig", errors="replace"))
                except (KeyError, OSError, RuntimeError):
                    return 1
    except (OSError, zipfile.BadZipFile):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--salida", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)
    texts, unreadable = _read_inputs(args.inputs)
    result = inventory_cpf_texts(texts, workers=max(1, args.workers))
    result["entradas_ilegibles"] = unreadable
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
