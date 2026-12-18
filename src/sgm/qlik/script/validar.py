"""Validador estático del script Qlik, sin tenant.

Comprueba cada sentencia con lo que dicen las páginas de `docs/referencia/qlik/`:

- cada sentencia termina en `;` salvo las de control (`IF … THEN`, `ELSE`, `END IF`, `FOR`, `NEXT`,
  `DO`, `LOOP`, `SUB`, `END SUB`; `if.md`, `for.md`, `do.md`, `subroutine.md`);
- los bloques están balanceados;
- toda función usada está en `rules/qlik/catalogo/funciones.yaml` con contexto `script`;
- toda tabla de `RESIDENT`, `JOIN ([T])`, `CONCATENATE ([T])`, `STORE [T]`, `DROP TABLE [T]` y
  `Peek(…, 'T')` se creó antes y no se descartó (`resident.md`, `drop.md`);
- un `LOAD` con etiqueta lleva `NoConcatenate`, `Concatenate`, `Generic`, `CrossTable` o `Mapping`
  para que Qlik no lo concatene a otra tabla con los mismos campos (`concatenate-tables.md`).

Una sentencia que falla se sustituye por un pendiente `Q-VALIDACION-*`; el validador nunca aborta.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import yaml

from sgm.qlik.script.modelo import Programa, Sentencia

CATALOGO = Path(__file__).resolve().parents[4] / "rules" / "qlik" / "catalogo" / "funciones.yaml"
_CONTROL = re.compile(r"(?i)^(if\b.*\bthen|else|elseif\b.*\bthen|end\s+if|for\b|next\b|do\b|loop\b"
                      r"|sub\b|end\s+sub)")
_PREFIJOS = {"concatenate", "join", "left", "right", "inner", "outer", "crosstable", "generic",
             "mapping", "noconcatenate", "load", "select", "from", "into", "resident", "keep",
             "trace", "while", "until", "then", "to", "step", "by", "in", "and", "or", "not",
             "where", "group", "order", "as", "distinct", "inline"}
_ETIQUETA = re.compile(r"^\s*\[([^\]]+)\]\s*:")
_LLAMADA = re.compile(r"([A-Za-z_][A-Za-z_0-9]*#?)\s*\(")
_REF = re.compile(r"(?i)\b(?:resident|concatenate\s*\(|(?:left|right|inner|outer)?\s*join\s*\()\s*"
                  r"\[([^\]]+)\]|\bstore\s+\[([^\]]+)\]|\bdrop\s+table\s+\[([^\]]+)\]")
_PEEK = re.compile(r"(?i)\b(?:peek|noofrows)\s*\([^)]*?'([^'$]+)'\s*\)")


@dataclass(frozen=True)
class Hallazgo:
    codigo: str
    motivo: str


@lru_cache(maxsize=1)
def _funciones_script() -> frozenset[str]:
    entradas = yaml.safe_load(CATALOGO.read_text(encoding="utf-8"))["entries"]
    return frozenset(e["nombre"].lower() for e in entradas if "script" in e["contexto"])


_LIMPIAR = re.compile(
    r"//[^\n]*|/\*.*?(?:\*/|\Z)|'(?:[^']|'')*'?|\"(?:[^\"]|\"\")*\"?|\[[^\]]*\]?", re.DOTALL
)


def _limpio(m: re.Match[str]) -> str:
    t = m.group()
    if t[0] == "/":
        return ""
    if t[0] in "'\"":
        return t[0] * 2
    return t


def limpiar(texto: str) -> str:
    """Quita comentarios y cambia el contenido de las cadenas por `''`; deja `[…]` y `$(…)`."""
    return _LIMPIAR.sub(_limpio, texto)


def _sin_corchetes(texto: str) -> str:
    return re.sub(r"\[[^\]]*\]", "[]", texto)


def validar_sentencia(
    s: Sentencia, tablas: set[str], pendientes: set[str] | None = None
) -> Hallazgo | None:
    """Primer problema de una sentencia (o `None`); actualiza `tablas` con lo que crea y borra.

    `pendientes` son tablas que un paso pendiente debía crear: leerlas no es un error de la
    sentencia (`Q-ENTRADA-PENDIENTE`, que la deja parcial) y lo que ella cree hereda la marca.
    """
    limpio = limpiar(s.texto).strip()
    if not limpio:
        return None
    if _CONTROL.match(limpio):
        return None
    if not limpio.endswith(";") and not re.match(r"(?i)^\$\(", limpio):
        return Hallazgo("Q-VALIDACION-PUNTO-Y-COMA", "la sentencia no termina en `;`")
    # El texto de `SQL …` es del motor (Impala), no de Qlik: no se le piden funciones de Qlik.
    propio = re.split(r"(?im)^\s*SQL\b", limpio, maxsplit=1)[0]
    sin = _sin_corchetes(propio)
    # El valor de un `SET` es texto que Qlik no evalúa (puede ser SQL de varias líneas).
    revisar = [] if re.match(r"(?i)^set\b", limpio) else _LLAMADA.finditer(sin)
    for m in revisar:
        nombre = m.group(1).lower()
        if nombre in _PREFIJOS or nombre.startswith("$"):
            continue
        if nombre not in _funciones_script():
            return Hallazgo("Q-VALIDACION-FUNCION",
                            f"{m.group(1)} no está en el catálogo de funciones de script")
    etiqueta = _ETIQUETA.match(limpio)
    if etiqueta and re.search(r"(?i)\bload\b", sin) and not re.search(
        r"(?i)\b(noconcatenate|concatenate|generic|crosstable|mapping)\b", sin
    ):
        return Hallazgo("Q-VALIDACION-CONCATENACION", "un LOAD con etiqueta sin NoConcatenate")
    referidas = [g for m in _REF.finditer(limpio) for g in m.groups() if g]
    referidas += [m.group(1) for m in _PEEK.finditer(s.texto)]
    faltan = [n for n in referidas if "$(" not in n and n not in tablas]
    duras = [n for n in faltan if pendientes is None or n not in pendientes]
    if duras:
        return Hallazgo("Q-VALIDACION-TABLA", f"la tabla [{duras[0]}] no existe en ese punto")
    for m in re.finditer(r"(?i)\bdrop\s+table\s+\[([^\]]+)\]", limpio):
        tablas.discard(m.group(1))
    if etiqueta and "$(" not in etiqueta.group(1):
        tablas.add(etiqueta.group(1))
    heredadas = [n for n in referidas if pendientes and n in pendientes]
    if heredadas:
        if etiqueta and "$(" not in etiqueta.group(1):
            pendientes.add(etiqueta.group(1))
        return Hallazgo("Q-ENTRADA-PENDIENTE",
                        f"la tabla [{heredadas[0]}] viene de un paso que quedó pendiente")
    return None


def _balanceados(sentencias: list[Sentencia]) -> list[Hallazgo]:
    pares = {"if": "end if", "for": "next", "do": "loop", "sub": "end sub"}
    pila: list[str] = []
    problemas: list[Hallazgo] = []
    for s in sentencias:
        limpio = limpiar(s.texto).strip().lower()
        if re.match(r"if\b.*\bthen", limpio):
            pila.append("if")
        elif re.match(r"(for|do|sub)\b", limpio):
            pila.append(limpio.split()[0])
        elif re.match(r"(end\s+if|next|loop|end\s+sub)\b", limpio):
            palabra = re.match(r"(end\s+if|next|loop|end\s+sub)", limpio)
            cierre = re.sub(r"\s+", " ", palabra.group(1)) if palabra else ""
            if not pila or pares[pila[-1]] != cierre:
                problemas.append(Hallazgo("Q-VALIDACION-BLOQUES", f"`{cierre}` sin su apertura"))
            else:
                pila.pop()
    problemas += [Hallazgo("Q-VALIDACION-BLOQUES", f"`{p}` sin cerrar") for p in pila]
    return problemas


def validar_programa(programa: Programa) -> list[Hallazgo]:
    """Sustituye por pendientes las sentencias inválidas y devuelve los hallazgos de bloques."""
    encontrados: list[Hallazgo] = []
    tablas: set[str] = set()
    pendientes = set(programa.tablas_pendientes)
    for seccion in programa.secciones:
        nuevas: list[Sentencia] = []
        for s in seccion.sentencias:
            hallazgo = validar_sentencia(s, tablas, pendientes)
            if hallazgo is None or s.estado == "pendiente":
                nuevas.append(s)
                continue
            if hallazgo.codigo == "Q-ENTRADA-PENDIENTE":
                if s.estado == "reemplazado":
                    nuevas.append(s)
                else:
                    nuevas.append(replace(
                        s, estado="parcial", codigo=s.codigo or hallazgo.codigo,
                        motivo="; ".join(filter(None, [s.motivo, hallazgo.motivo]))))
                continue
            etiqueta = _ETIQUETA.match(limpiar(s.texto).strip())
            if etiqueta:  # lo que esa sentencia debía crear queda como tabla pendiente
                pendientes.add(etiqueta.group(1))
            encontrados.append(hallazgo)
            nuevas.append(replace(
                s,
                texto=f"// Pendiente: {hallazgo.codigo} — {hallazgo.motivo}",
                estado="pendiente", codigo=hallazgo.codigo, motivo=hallazgo.motivo,
                sas=s.sas or f"Qlik rechazado:\n{s.texto}",
            ))
        seccion.sentencias = nuevas
    encontrados += _balanceados(programa.sentencias())
    return encontrados
