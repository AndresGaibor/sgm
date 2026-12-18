"""Traductor de una expresión SAS/SQL a una expresión Qlik (script o campo calculado de DataFlow).

`render(texto, contexto, esquema, no_nulas)` devuelve una `Traduccion`: el texto Qlik, o `None` con
el código del pendiente. Un `parcial` dice por qué la equivalencia no es exacta. Las referencias
`&x` pasan a `$(x)` (expansión de signos de dólar, `dollar-sign-expansion.md`).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Literal

from sgm.qlik.expresiones import arbol as a
from sgm.qlik.expresiones import faltantes
from sgm.qlik.expresiones.analizador import ErrorAnalisis, analizar
from sgm.qlik.expresiones.funciones import Pendiente, llamar
from sgm.qlik.expresiones.registro import PAGINAS, SOLO_SCRIPT

Contexto = Literal["script", "dataflow"]
Columna = Callable[[str | None, str], str]  # (alias de tabla, nombre SAS) -> nombre de campo Qlik
_REF = re.compile(r"&([A-Za-z_]\w*)\.?")
_OPS = {"=": "=", "<>": "<>", "<": "<", "<=": "<=", ">": ">", ">=": ">=", "+": "+", "-": "-",
        "*": "*", "/": "/", "**": "^", "and": "and", "or": "or", "||": "&"}
_MESES = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
_FECHA = re.compile(r"(?i)^(\d{1,2})([A-Z]{3})(\d{2}|\d{4})$")


@dataclass(frozen=True)
class Traduccion:
    texto: str | None
    estado: Literal["soportado", "parcial", "pendiente"]
    codigos: tuple[str, ...] = ()
    notas: tuple[str, ...] = ()
    columnas: tuple[str, ...] = ()


class Traductor:
    def __init__(
        self,
        contexto: Contexto,
        esquema: Mapping[str, str],
        no_nulas: Collection[str],
        columna: Columna | None = None,
        valores: Mapping[str, str] | None = None,
        banderas: Callable[[str, str], str] | None = None,
        formatos: Mapping[str, object] | None = None,
    ) -> None:
        self.contexto, self.esquema = contexto, {k.casefold(): v for k, v in esquema.items()}
        self.columna = columna or (lambda _tabla, nombre: nombre)
        # Valor actual de una variable de un DATA step con estado (`x` -> expresión Qlik) y
        # expresión de `FIRST.v` / `LAST.v` (tabla "first"/"last", variable BY).
        self.valores = {k.casefold(): v for k, v in (valores or {}).items()}
        self.banderas = banderas
        self.formatos = {k.lower(): v for k, v in (formatos or {}).items()}  # PROC FORMAT
        self.no_nulas = {c.casefold() for c in no_nulas}
        self.codigos: list[str] = []
        self.notas: list[str] = []
        self.columnas: list[str] = []

    # --- servicios para las reglas de funciones ------------------------------------------
    def parcial(self, codigo: str, nota: str) -> None:
        if codigo not in self.codigos:
            self.codigos.append(codigo)
            self.notas.append(f"{codigo}: {nota}")

    def fn(self, nombre: str, *args: str) -> str:
        if nombre not in PAGINAS:
            raise Pendiente("Q-FUNCION-SIN-PAGINA", f"{nombre} no tiene página de referencia")
        if self.contexto == "dataflow" and nombre in SOLO_SCRIPT:
            raise Pendiente("Q-SOLO-SCRIPT", f"{nombre} solo existe en el script de carga")
        return f"{nombre}({', '.join(args)})"

    # --- tipos ---------------------------------------------------------------------------
    def tipo(self, e: a.Expr) -> str | None:
        if isinstance(e, (a.Num, a.Perdido, a.Fecha)):
            return faltantes.NUMERICO
        if isinstance(e, a.Cad):
            return faltantes.CARACTER
        if isinstance(e, a.Col):
            return self.esquema.get(e.nombre.casefold())
        return None

    def puede_faltar(self, e: a.Expr) -> bool:
        return isinstance(e, a.Col) and e.nombre.casefold() not in self.no_nulas

    # --- traducción ----------------------------------------------------------------------
    def e(self, e: a.Expr) -> str:  # noqa: C901 - un despacho por tipo de nodo
        if isinstance(e, a.Num):
            return e.valor
        if isinstance(e, a.Cad):
            return self._cadena(e)
        if isinstance(e, a.Fecha):
            return self._fecha(e)
        if isinstance(e, a.Col):
            if e.tabla and e.tabla.lower() in {"first", "last"} and self.banderas:
                return self.banderas(e.tabla.lower(), e.nombre)
            if e.tabla is None and e.nombre.casefold() in self.valores:
                return f"({self.valores[e.nombre.casefold()]})"
            campo = self.columna(e.tabla, e.nombre)
            if campo not in self.columnas:
                self.columnas.append(campo)
            return f"[{campo}]"
        if isinstance(e, a.Ref):
            return f"$({e.nombre})"
        if isinstance(e, a.Perdido):
            return "Null()"
        if isinstance(e, a.Llamada):
            return self._llamada(e)
        if isinstance(e, a.Bin):
            return self._bin(e)
        if isinstance(e, a.Un):
            if isinstance(e.e, a.Num) and e.op in {"-", "+"}:
                return f"{e.op}{e.e.valor}" if e.op == "-" else e.e.valor
            return f"(not {self.e(e.e)})" if e.op == "not" else f"({e.op}{self.e(e.e)})"
        if isinstance(e, a.Caso):
            return self._caso(e)
        if isinstance(e, a.EnLista):
            return self._en_lista(e)
        if isinstance(e, a.Entre):
            x, lo, hi = self.e(e.e), self.e(e.bajo), self.e(e.alto)
            dentro = f"({x} >= {lo} and {x} <= {hi})"
            return f"(not {dentro})" if e.negado else dentro
        if isinstance(e, a.Como):
            return self._como(e)
        if isinstance(e, a.EsNulo):
            prueba = faltantes.es_faltante(self.e(e.e), self.tipo(e.e))
            return f"(not ({prueba}))" if e.negado else f"({prueba})"
        raise Pendiente("Q-EXPRESION-SIN-MODELO", type(e).__name__)

    def _cadena(self, e: a.Cad) -> str:
        valor = e.valor
        if "$(" in valor:
            raise Pendiente("Q-DOLAR-EN-LITERAL", "el literal contiene `$(`")
        if e.interpolada:
            valor = _REF.sub(lambda m: f"$({m.group(1)})", valor)
        return "'" + valor.replace("'", "''") + "'"

    def _fecha(self, e: a.Fecha) -> str:
        m = _FECHA.match(e.valor)
        if not m or m.group(2).upper() not in _MESES:
            raise Pendiente("Q-FECHA-LITERAL", f"literal de fecha {e.valor!r}")
        anio = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
        return self.fn("MakeDate", str(anio), str(_MESES[m.group(2).upper()]), str(int(m.group(1))))

    def _llamada(self, e: a.Llamada) -> str:
        if e.nombre == "missing" and len(e.args) == 1:
            return f"({faltantes.es_faltante(self.e(e.args[0]), self.tipo(e.args[0]))})"
        return llamar(self, e.nombre, e.args)

    def _bin(self, e: a.Bin) -> str:
        if e.op in {"=", "<>"} and isinstance(e.der, a.Perdido):
            prueba = faltantes.es_faltante(self.e(e.izq), self.tipo(e.izq))
            return f"({prueba})" if e.op == "=" else f"(not ({prueba}))"
        if e.op in {"=", "<>"} and isinstance(e.der, a.Cad) and e.der.valor.strip() == "":
            prueba = faltantes.es_faltante(self.e(e.izq), faltantes.CARACTER)
            return f"({prueba})" if e.op == "=" else f"(not ({prueba}))"
        izq, der = self.e(e.izq), self.e(e.der)
        if e.op in {"<", "<=", "<>"}:
            nula = self.puede_faltar(e.izq)
            if nula and self.tipo(e.izq) is None:
                self.parcial("Q-FALTANTES-ORDEN", "SAS ordena el faltante por debajo de todo "
                             "número; se antepone el test de faltante (lrcon, Missing Values)")
            return faltantes.comparacion(_OPS[e.op], izq, der, self.tipo(e.izq), nula)
        return f"({izq} {_OPS[e.op]} {der})"

    def _caso(self, e: a.Caso) -> str:
        texto = self.e(e.sino) if e.sino is not None else "Null()"
        for cond, valor in reversed(e.ramas):
            texto = self.fn("If", self.e(cond), self.e(valor), texto)
        return texto

    def _en_lista(self, e: a.EnLista) -> str:
        x = self.e(e.e)
        dentro = f"({self.fn('Match', x, *[self.e(i) for i in e.items])} > 0)"
        return f"(not {dentro})" if e.negado else dentro

    def _como(self, e: a.Como) -> str:
        if not isinstance(e.patron, a.Cad):
            raise Pendiente("Q-LIKE-NO-LITERAL", "LIKE con patrón no literal")
        patron = e.patron.valor.replace("%", "*").replace("_", "?")
        texto = f"({self.fn('WildMatch', self.e(e.e), self._cadena(a.Cad(patron)))} > 0)"
        return f"(not {texto})" if e.negado else texto


_BOOLEANAS = frozenset({"=", "<>", "<", "<=", ">", ">=", "and", "or"})


def es_booleana(nodo: a.Expr) -> bool:
    """Comparación u operador lógico: Qlik lo da como -1/0 (mathematical-functions.md); SAS, 1/0."""
    if isinstance(nodo, a.Bin):
        return nodo.op in _BOOLEANAS
    if isinstance(nodo, a.Un):
        return nodo.op == "not"
    if isinstance(nodo, a.Llamada):
        return nodo.nombre == "missing"
    return isinstance(nodo, (a.EnLista, a.Entre, a.Como, a.EsNulo))


def render(
    texto: str,
    contexto: Contexto = "script",
    esquema: Mapping[str, str] | None = None,
    no_nulas: Collection[str] = (),
    columna: Columna | None = None,
    valores: Mapping[str, str] | None = None,
    banderas: Callable[[str, str], str] | None = None,
    formatos: Mapping[str, object] | None = None,
    sql: bool = False,
    valor: bool = False,
) -> Traduccion:
    """Traduce `texto`; nunca lanza. `esquema` da el tipo (`num`/`char`) de cada columna y
    `columna` resuelve el nombre Qlik de un campo (grafía, alias de tabla, renombres de un join).
    Con `valor=True` el resultado es un valor de SAS: una comparación da 1/0, no -1/0."""
    t = Traductor(contexto, esquema or {}, no_nulas, columna, valores, banderas, formatos)
    try:
        arbol = analizar(texto, sql)
        resultado = t.e(arbol)
        if valor and es_booleana(arbol):
            resultado = f"If({resultado}, 1, 0)"
    except ErrorAnalisis as error:
        return Traduccion(None, "pendiente", ("Q-EXPRESION-NO-ENTENDIDA",),
                          (f"Q-EXPRESION-NO-ENTENDIDA: {error}",))
    except Pendiente as pendiente:
        return Traduccion(None, "pendiente", (pendiente.codigo,),
                          (f"{pendiente.codigo}: {pendiente.motivo}",), tuple(t.columnas))
    except Exception as error:  # noqa: BLE001 — `render` no lanza: la falla es un pendiente
        return Traduccion(None, "pendiente", ("Q-EXPRESION-ERROR-INTERNO",),
                          (f"Q-EXPRESION-ERROR-INTERNO: {type(error).__name__}",))
    estado = "parcial" if t.codigos else "soportado"
    return Traduccion(resultado, estado, tuple(t.codigos), tuple(t.notas), tuple(t.columnas))
