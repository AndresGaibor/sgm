"""Funciones SAS a su equivalente Qlik. Cada regla emite solo nombres de `registro.PAGINAS`.

Las páginas SAS están en `docs/referencia/sas/lefunctionsref` y `leforinforref` (formats); las de
Qlik, en `docs/referencia/qlik/`. Lo que no tiene equivalencia demostrada lanza `Pendiente` con su
código, nunca un valor supuesto.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TYPE_CHECKING

from sgm.qlik.expresiones import arbol as a

if TYPE_CHECKING:
    from sgm.qlik.expresiones.render import Traductor


class Pendiente(Exception):
    def __init__(self, codigo: str, motivo: str) -> None:
        super().__init__(motivo)
        self.codigo, self.motivo = codigo, motivo


_SIMPLES = {
    "upcase": "Upper", "lowcase": "Lower", "propcase": "Capitalize", "strip": "Trim",
    "trim": "RTrim", "left": "LTrim", "abs": "Fabs", "ceil": "Ceil", "floor": "Floor",
    "sqrt": "Sqrt", "log": "Log", "log10": "Log10", "exp": "Exp", "sign": "Sign",
    "year": "Year", "month": "Month", "day": "Day", "substr": "Mid", "substrn": "Mid",
    "tranwrd": "Replace", "mean": "RangeAvg", "hour": "Hour", "minute": "Minute",
    "second": "Second", "byte": "Chr", "datepart": "Floor", "substring": "Mid",
    "sum": "RangeSum", "min": "RangeMin",
    "max": "RangeMax", "coalesce": "Coalesce", "coalescec": "Coalesce",
    "qtr": "Quarter", "ceilz": "Ceil", "floorz": "Floor",
}
_ARIDAD = {
    "upcase": (1, 1), "lowcase": (1, 1), "propcase": (1, 1), "strip": (1, 1), "trim": (1, 1),
    "left": (1, 1), "abs": (1, 1), "ceil": (1, 1), "floor": (1, 1), "sqrt": (1, 1),
    "log": (1, 1), "log10": (1, 1), "exp": (1, 1), "sign": (1, 1), "year": (1, 1),
    "month": (1, 1), "day": (1, 1), "substr": (2, 3), "substrn": (2, 3), "tranwrd": (3, 3),
    "hour": (1, 1), "minute": (1, 1), "second": (1, 1), "byte": (1, 1), "datepart": (1, 1),
    "substring": (2, 3),
    "mean": (2, 99), "sum": (2, 99), "min": (2, 99), "max": (2, 99), "coalesce": (2, 99),
    "coalescec": (2, 99), "qtr": (1, 1), "ceilz": (1, 1), "floorz": (1, 1),
}
_FORMATO_FECHA = {"yymmdd10": "YYYY-MM-DD", "date9": "DDMMMYYYY", "ddmmyy10": "DD/MM/YYYY",
                  "mmddyy10": "MM/DD/YYYY", "yymmn6": "YYYYMM"}
_Z = re.compile(r"(?i)^z(\d+)\.?\d*$")


def _formato(arg: a.Expr) -> str:
    if isinstance(arg, a.Col):
        return arg.nombre.lower().rstrip(".")
    if isinstance(arg, a.Num):
        return arg.valor
    raise Pendiente("Q-FORMATO-SIN-EQUIVALENTE", "formato no literal")


def _formato_usuario(t: Traductor, x: str, fmt, es_texto: bool) -> str:
    """`PUT(x, formato)` con un formato de PROC FORMAT: `If` anidados sobre sus pares."""
    texto = t.e(a.Cad(fmt.otro)) if fmt.otro is not None else "Null()"
    for clave, valor in reversed(fmt.rangos):
        clave_q = t.e(a.Cad(clave)) if es_texto else clave
        texto = t.fn("If", f"{x} = {clave_q}", t.e(a.Cad(valor)), texto)
    return texto


def _put(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    x, fmt = t.e(args[0]), _formato_texto(args[1])
    if fmt in t.formatos:
        return _formato_usuario(t, x, t.formatos[fmt], fmt.startswith("$"))
    if m := _Z.match(fmt):
        return t.fn("Num", x, "'" + "0" * int(m.group(1)) + "'")
    if fmt in _FORMATO_FECHA:
        return t.fn("Date", x, f"'{_FORMATO_FECHA[fmt]}'")
    if fmt.startswith(("best", "$char", "$", "char")) or fmt.rstrip(".").isdigit():
        return t.fn("Text", x)
    raise Pendiente("Q-FORMATO-SIN-EQUIVALENTE", f"PUT con el formato {fmt}")


def _input(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    x, fmt = t.e(args[0]), _formato_texto(args[1])
    if fmt in _FORMATO_FECHA:
        return t.fn("Date#", x, f"'{_FORMATO_FECHA[fmt]}'")
    if fmt.startswith("best") or re.fullmatch(r"\d+(\.\d+)?", fmt.rstrip(".")):
        return t.fn("Num#", x)
    raise Pendiente("Q-FORMATO-SIN-EQUIVALENTE", f"INPUT con el informat {fmt}")


def _formato_texto(arg: a.Expr) -> str:
    if isinstance(arg, a.Cad):
        return arg.valor.lower().rstrip(".")
    return _formato(arg)


def _cat(t: Traductor, nombre: str, args: tuple[a.Expr, ...]) -> str:
    envoltura = {"cat": None, "cats": "Trim", "catt": "RTrim"}.get(nombre)
    partes = [t.fn(envoltura, t.e(x)) if envoltura else t.e(x) for x in args]
    if nombre != "cat":
        t.parcial("Q-CAT-FALTANTES", f"{nombre.upper()} omite faltantes; la concatenación no")
    return "(" + " & ".join(partes) + ")"


def _catx(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    sep = t.e(args[0])
    partes = [t.fn("Trim", t.e(x)) for x in args[1:]]
    t.parcial("Q-CAT-FALTANTES", "CATX omite faltantes y su separador; la concatenación no")
    return "(" + f" & {sep} & ".join(partes) + ")"


def _intnx(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) < 3 or not isinstance(args[0], a.Cad):
        raise Pendiente("Q-INTNX-NO-LITERAL", "INTNX con intervalo no literal")
    unidad = args[0].valor.lower()
    alinea = args[3].valor.lower() if len(args) > 3 and isinstance(args[3], a.Cad) else "b"
    fecha, n = t.e(args[1]), t.e(args[2])
    if unidad == "month" and alinea in {"b", "beginning"}:
        return t.fn("MonthStart", fecha, n)
    if unidad == "month" and alinea in {"e", "end"}:
        return t.fn("MonthEnd", fecha, n)
    if unidad == "month" and alinea in {"s", "same", "sameday"}:
        return t.fn("AddMonths", fecha, n)
    if unidad == "day":
        return f"({fecha} + {n})"
    raise Pendiente("Q-INTNX-INTERVALO", f"INTNX('{unidad}', …, '{alinea}') sin equivalencia")


def _mdy(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    mes, dia, anio = (t.e(x) for x in args)
    return t.fn("MakeDate", anio, mes, dia)


def _round(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    return t.fn("Round", *[t.e(x) for x in args])


def _mod(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    t.parcial("Q-MOD-SIGNO", "MOD de SAS toma el signo del dividendo; Mod de Qlik, el del divisor")
    return t.fn("Mod", t.e(args[0]), t.e(args[1]))


def _int(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    x = t.e(args[0])
    return t.fn("If", f"{x} >= 0", t.fn("Floor", x), t.fn("Ceil", x))


def _length(t: Traductor, nombre: str, args: tuple[a.Expr, ...]) -> str:
    if nombre == "length":
        t.parcial("Q-LENGTH-BLANCO", "LENGTH de SAS da 1 para un blanco; Len da 0")
    return t.fn("Len", t.fn("RTrim", t.e(args[0])))


def _find(t: Traductor, nombre: str, args: tuple[a.Expr, ...]) -> str:
    if len(args) > 2:
        raise Pendiente("Q-FIND-MODIFICADOR", f"{nombre.upper()} con modificadores o inicio")
    return t.fn("Index", t.e(args[0]), t.e(args[1]))


def _compress(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) == 1:
        return t.fn("Replace", t.e(args[0]), "' '", "''")
    if len(args) > 2:
        raise Pendiente("Q-COMPRESS-MODIFICADOR", "COMPRESS con modificadores")
    return t.fn("PurgeChar", t.e(args[0]), t.e(args[1]))


def _scan(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) != 3 or not isinstance(args[2], a.Cad) or len(args[2].valor) != 1:
        raise Pendiente("Q-SCAN-DELIMITADORES", "SCAN con varios delimitadores o por omisión")
    t.parcial("Q-SCAN-DELIMITADORES", "SCAN junta delimitadores seguidos; SubField no")
    return t.fn("SubField", t.e(args[0]), t.e(args[2]), t.e(args[1]))


def _ifn(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) != 3:
        raise Pendiente("Q-IFN-CUATRO-ARGUMENTOS", "IFN/IFC con valor para faltante")
    return t.fn("If", *[t.e(x) for x in args])


def _repeat(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    return t.fn("Repeat", t.e(args[0]), f"({t.e(args[1])} + 1)")


def _hoy(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    return t.fn("Today")


def _monotonic(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    t.parcial("P-MONOTONIC-NO-DOCUMENTADA", "MONOTONIC no figura en lefunctionsref; se toma como "
              "el número de fila de la consulta (RowNo)")
    return "RowNo()"


def _datetime(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    t.parcial("Q-FECHA-EPOCA", "DATETIME cuenta segundos desde 1960 y Now() días desde 1899; "
              "solo coinciden al formatear")
    return t.fn("Now")


def _ranuni(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    t.parcial("Q-ALEATORIO-SEMILLA", "RANUNI con semilla es reproducible; Rand() no lo es")
    return t.fn("Rand")


def _countw(t: Traductor, args: tuple[a.Expr, ...]) -> str:
    if len(args) == 2 and isinstance(args[1], a.Cad) and len(args[1].valor) == 1:
        sep = t.e(args[1])
    elif len(args) == 1:
        sep = "' '"
    else:
        raise Pendiente("Q-COUNTW-DELIMITADORES", "COUNTW con varios delimitadores")
    t.parcial("Q-COUNTW-SEPARADORES", "COUNTW ignora delimitadores seguidos; SubStringCount no")
    return f"({t.fn('SubStringCount', t.fn('Trim', t.e(args[0])), sep)} + 1)"


_ESPECIALES: dict[str, Callable] = {
    "datetime": _datetime, "ranuni": _ranuni, "countw": _countw,
    "put": _put, "input": _input, "intnx": _intnx, "mdy": _mdy, "round": _round, "mod": _mod,
    "int": _int, "compress": _compress, "scan": _scan, "ifn": _ifn, "ifc": _ifn,
    "repeat": _repeat, "today": _hoy, "date": _hoy, "monotonic": _monotonic,
    "catx": _catx, "putn": _put, "putc": _put, "inputn": _input, "inputc": _input,
}


def llamar(t: Traductor, nombre: str, args: tuple[a.Expr, ...]) -> str:
    """Texto Qlik de `nombre(args)`. Lanza `Pendiente` si no hay equivalencia demostrada."""
    nombre = nombre.removeprefix("fn_")  # `%upcase(x)` normalizado por PROC SQL
    try:
        return _llamar(t, nombre, args)
    except (IndexError, ValueError, TypeError):  # número de argumentos que la regla no admite
        raise Pendiente("Q-ARIDAD", f"{nombre.upper()} con {len(args)} argumento(s)") from None


def _llamar(t: Traductor, nombre: str, args: tuple[a.Expr, ...]) -> str:
    from sgm.qlik.expresiones.funciones_conteo import CONTEO  # import tardío: él importa Pendiente

    if nombre in _ESPECIALES:
        return _ESPECIALES[nombre](t, args)
    if nombre in CONTEO:
        return CONTEO[nombre](t, args)
    if nombre in {"cat", "cats", "catt"}:
        return _cat(t, nombre, args)
    if nombre in {"length", "lengthn"}:
        return _length(t, nombre, args)
    if nombre in {"index", "find"}:
        return _find(t, nombre, args)
    if nombre in _SIMPLES:
        if nombre in {"sum", "mean", "min", "max"} and len(args) == 1:
            raise Pendiente("Q-AGREGADO-EN-EXPRESION", f"{nombre.upper()} con un argumento")
        bajo, alto = _ARIDAD[nombre]
        if not bajo <= len(args) <= alto:
            raise Pendiente("Q-ARIDAD", f"{nombre.upper()} con {len(args)} argumento(s)")
        return t.fn(_SIMPLES[nombre], *[t.e(x) for x in args])
    raise Pendiente("Q-FUNCION-SIN-EQUIVALENTE", f"{nombre.upper()} sin equivalente documentado")
