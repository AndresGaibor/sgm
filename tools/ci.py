"""Un solo comando para cerrar un hito: `ruff`, suite incremental, oráculo y `qlik-script`.

Uso:
    uv run python tools/ci.py              todo
    uv run python tools/ci.py --sin-suite  sin la suite (para iterar)
    uv run python tools/ci.py --completo   suite completa sin caché
    uv run python tools/ci.py --tablero    añade la fotografía informativa del tablero

Pasos, en orden:
1. `ruff check .`
2. Suite incremental (`tools/pruebas_incrementales.py`): solo los módulos cuyas entradas cambiaron.
   Es completa sin caché si la última completa tiene más de 24 h, si cambia la sal
   (`pyproject.toml`, `uv.lock`, herramientas de caché) o con `--completo`.
3. `tools/corpus.py oraculo todos --verificar`, que regenera el esperado de cada caso y lo compara.
4. `tools/corpus.py qlik todos --verificar`.
5. Con `--tablero`, el tablero (`tools/tablero.py`): informativo, no puede hacer fallar el cierre.

Cada paso tiene su límite de segundos (`Paso.limite`) y se corta al llegar: un test colgado deja de
costar horas.

Al terminar deja el resultado en `.cache/validacion/` (`tools/validacion.py`): el gancho
`pre-commit` rechaza un commit si el árbol cambió desde este cierre o si algún paso obligatorio
quedó en rojo. `--sin-registro` existe solo para las pruebas del propio cierre.

Código de salida: 0 si todos los pasos obligatorios pasan; 1 si alguno falla; 2 si el uso no vale.
De cada paso fallido se imprime la cola de su salida, que es lo que hace falta para arreglarlo.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import validacion  # noqa: E402

COLA = 25


@dataclass(frozen=True)
class Paso:
    """Un paso del cierre: nombre para el informe y comando que se ejecuta.

    `limite` son los segundos que se le dan antes de cortarlo. Un cuelgue de la suite costaba horas
    porque nada la cortaba: el cierre lo dice y sigue.
    """

    nombre: str
    comando: tuple[str, ...]
    obligatorio: bool = True
    limite: float = 900.0


@dataclass(frozen=True)
class Resultado:
    """Lo que dejó un paso: si falló, cuánto tardó y la cola de su salida."""

    paso: Paso
    codigo: int
    segundos: float
    salida: str

    @property
    def ok(self) -> bool:
        return self.codigo == 0 or not self.paso.obligatorio

    @property
    def marca(self) -> str:
        if self.codigo == 0:
            return "OK"
        return "FALLA" if self.paso.obligatorio else "aviso"


def pasos(con_suite: bool, con_tablero: bool, completo: bool = False) -> list[Paso]:
    """Los pasos del cierre, en el orden en que se ejecutan."""
    python = sys.executable
    lista = [
        Paso("ruff", ("ruff", "check", "."), limite=300),
        Paso(
            "oráculo del corpus",
            (python, "tools/corpus.py", "oraculo", "todos", "--verificar"),
            limite=900,
        ),
        Paso(
            "qlik-script",
            (python, "tools/corpus.py", "qlik", "todos", "--verificar"),
            limite=900,
        ),
    ]
    if con_suite:
        suite = (python, "tools/pruebas_incrementales.py", *(("--completo",) if completo else ()))
        lista.insert(1, Paso("suite", suite, limite=1800))
    if con_tablero:
        lista.append(Paso("tablero", (python, "tools/tablero.py", "--markdown"), False, 600))
    return lista


def _comando(partes: tuple[str, ...]) -> list[str]:
    """`ruff` se resuelve en el PATH del entorno de uv; el resto ya viene con el python del venv."""
    if partes[0] == "ruff":
        return [str(Path(sys.executable).parent / "ruff"), *partes[1:]]
    return list(partes)


def ejecutar(paso: Paso) -> Resultado:
    """Corre el paso en la raíz del repositorio y guarda la cola de la salida combinada."""
    inicio = time.perf_counter()
    try:
        proceso = subprocess.run(
            _comando(paso.comando),
            cwd=REPO,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=paso.limite,
        )
    except subprocess.TimeoutExpired as corte:
        segundos = time.perf_counter() - inicio
        cola = [linea for linea in _texto(corte.stdout).splitlines() if linea.strip()][-COLA:]
        cola.append(f"cortado a los {paso.limite:.0f} s: el paso no terminó")
        return Resultado(paso, 1, segundos, "\n".join(cola))
    segundos = time.perf_counter() - inicio
    lineas = [linea for linea in (proceso.stdout + proceso.stderr).splitlines() if linea.strip()]
    return Resultado(paso, proceso.returncode, segundos, "\n".join(lineas[-COLA:]))


def _texto(salida: str | bytes | None) -> str:
    """Lo que alcanzó a imprimir un paso cortado, venga como texto o como bytes."""
    if salida is None:
        return ""
    return salida.decode("utf-8", "replace") if isinstance(salida, bytes) else salida


def informe(resultados: list[Resultado]) -> str:
    """Tabla Markdown con el resultado de cada paso y la cifra que deja la suite."""
    lineas = ["", "| Paso | Resultado | Segundos |", "|---|---|---:|"]
    for resultado in resultados:
        lineas.append(
            f"| {resultado.paso.nombre} | {resultado.marca} | {resultado.segundos:.1f} |"
        )
    return "\n".join(lineas)


PASOS_DE_VALIDACION = {
    "ruff": "ruff",
    "suite": "pytest",
    "oráculo del corpus": "oraculo",
}


def _resumen(resultado: Resultado) -> str:
    """La última línea con contenido: en pytest es la cifra, en ruff el veredicto."""
    lineas = [linea for linea in resultado.salida.splitlines() if linea.strip()]
    return lineas[-1] if lineas else ""


def registrar_cierre(
    resultados: list[Resultado],
    *,
    con_suite: bool,
    base: Path | None = None,
    repo: Path = REPO,
    huella: str | None = None,
) -> dict:
    """Deja en `.cache/validacion/` lo que el gancho `pre-commit` va a exigir.

    Con `con_suite=False` no se escribe el paso `ci`: un cierre sin la suite completa no autoriza
    un commit. Los pasos que sí corrieron se anotan igual, para que `validacion.py estado` diga qué
    falta.
    """
    actual = huella or validacion.huella_arbol(repo)
    for resultado in resultados:
        paso = PASOS_DE_VALIDACION.get(resultado.paso.nombre)
        if paso is None:
            continue
        validacion.registrar(
            paso,
            resultado.codigo == 0,
            _resumen(resultado),
            repo=repo,
            base=base,
            huella=actual,
        )
    if not con_suite:
        return validacion.leer_estado(base)
    fallos = [
        resultado.paso.nombre
        for resultado in resultados
        if resultado.paso.obligatorio and resultado.codigo != 0
    ]
    resumen = "Todo verde" if not fallos else f"Falla: {', '.join(fallos)}"
    return validacion.registrar(
        "ci", not fallos, resumen, repo=repo, base=base, huella=actual
    )


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-suite", action="store_true", help="omite `pytest -q`")
    parser.add_argument("--tablero", action="store_true", help="añade el tablero informativo")
    parser.add_argument("--completo", action="store_true", help="suite completa sin caché")
    parser.add_argument(
        "--sin-registro",
        action="store_true",
        help="no deja estado para el candado de commit (solo para pruebas)",
    )
    args = parser.parse_args(argv)
    resultados: list[Resultado] = []
    for paso in pasos(not args.sin_suite, args.tablero, args.completo):
        print(f"[{paso.nombre}] {paso.comando[0]} ...", flush=True)
        resultado = ejecutar(paso)
        resultados.append(resultado)
        print(f"[{paso.nombre}] {resultado.marca} en {resultado.segundos:.1f} s")
        if resultado.codigo != 0 and paso.obligatorio:
            print(resultado.salida)
        elif paso.nombre == "tablero":
            print(resultado.salida)
        elif paso.nombre == "suite" and resultado.salida:
            print(resultado.salida.splitlines()[-1])
    print(informe(resultados))
    if not args.sin_registro:
        registrar_cierre(resultados, con_suite=not args.sin_suite)
    fallos = [r for r in resultados if not r.ok]
    if fallos:
        print(f"Falla: {', '.join(r.paso.nombre for r in fallos)}.", file=sys.stderr)
        return 1
    print("Todo verde.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
