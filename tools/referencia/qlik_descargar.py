"""Descarga y sanea páginas oficiales de Qlik Cloud para `docs/referencia/qlik/`."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import re
import urllib.request
from pathlib import Path

try:
    from tools.referencia.qlik_fuentes import FUENTES, QlikFuente
except ModuleNotFoundError:
    from qlik_fuentes import FUENTES, QlikFuente


ROOT = Path(__file__).resolve().parents[2]
DESTINO = ROOT / "docs" / "referencia" / "qlik"
UA = {"User-Agent": "sgm-v2-reference-downloader/1.0"}


def leer(url: str, timeout: int = 60) -> str:
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


def _texto_principal(source: str) -> str:
    source = re.sub(r"(?is)<(script|style|nav|header|footer|aside).*?>.*?</\1>", " ", source)
    source = re.sub(r"(?is)<(main|article)[^>]*>", "\n", source)
    source = re.sub(r"(?is)</(main|article)>", "\n", source)
    source = re.sub(r"(?is)<h([1-6])[^>]*>(.*?)</h\1>", r"\n\1. \2\n", source)
    source = re.sub(r"(?is)<li[^>]*>(.*?)</li>", r"\n- \1", source)
    source = re.sub(r"(?is)<p[^>]*>(.*?)</p>", r"\n\1\n", source)
    source = re.sub(r"(?is)<[^>]+>", " ", source)
    text = html.unescape(source)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    marker = "DID THIS PAGE HELP YOU"
    if marker in text.upper():
        text = text[: text.upper().index(marker)]
    return text.strip() + "\n"


def escribir(fuente: QlikFuente, texto: str, destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    fecha = dt.date.today().isoformat()
    contenido = f"<!-- url: {fuente.url} -->\n<!-- descargado: {fecha} -->\n\n"
    contenido += f"# {fuente.titulo}\n\n{_texto_principal(texto)}"
    (destino / f"{fuente.slug}.md").write_text(contenido, encoding="utf-8")


def escribir_indice(fuentes: tuple[QlikFuente, ...] = FUENTES, destino: Path = DESTINO) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    lineas = [
        "# Índice de referencia Qlik",
        "",
        "| Slug | Título | URL | Contexto |",
        "|---|---|---|---|",
    ]
    for fuente in fuentes:
        contextos = ", ".join(fuente.contexto)
        lineas.append(f"| `{fuente.slug}` | {fuente.titulo} | {fuente.url} | {contextos} |")
    (destino / "INDEX.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def descargar(
    fuentes: tuple[QlikFuente, ...] = FUENTES, destino: Path = DESTINO
) -> tuple[int, int]:
    ok = fallos = 0
    for fuente in fuentes:
        try:
            escribir(fuente, leer(fuente.url), destino)
        except (OSError, TimeoutError, urllib.error.URLError):
            fallos += 1
        else:
            ok += 1
    escribir_indice(fuentes, destino)
    return ok, fallos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slug", action="append", help="Descarga solo estos slugs.")
    parser.add_argument("--destino", type=Path, default=DESTINO)
    args = parser.parse_args(argv)
    fuentes = tuple(f for f in FUENTES if not args.slug or f.slug in args.slug)
    ok, fallos = descargar(fuentes, args.destino)
    print(f"Qlik: {ok} descargadas, {fallos} pendientes; índice en {args.destino / 'INDEX.md'}")
    return 0 if not fallos else 1


if __name__ == "__main__":
    raise SystemExit(main())
