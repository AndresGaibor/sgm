"""Funciones numéricas del simulador: Round, Ceil, Floor, Mod, Sign, Fabs, Sqrt y Exp.

Referencias: `general-numeric-functions.md` (Round, Ceil y Floor redondean al múltiplo más cercano
de `step` desplazado por `offset`; Mod devuelve el resto no negativo de una división entera; Sign
devuelve 1, 0 o -1; Fabs devuelve el valor absoluto) y `sqrt.md` / `exp.md` (raíz cuadrada y e^x).

Supuestos no confirmados en las páginas consultadas: Round redondea la mitad hacia arriba (lejos de
cero en negativos); Mod exige enteros y divisor distinto de cero; Sqrt lanza en negativos porque
`sqrt.md` contradice su propio ejemplo en 0; Exp y Sqrt usan doble precisión.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Any

from .ayudas import Funcion, aridad, num, numerico_unario
from .errores import SimuladorNoSoporta
from .estado import Estado


def _multiplo(
    nombre: str, modo: str
) -> Callable[[tuple[Any, ...], Estado], object]:
    """Crea Round, Ceil o Floor: `offset + step * redondeo((x - offset) / step)`."""
    redondeo = {"round": ROUND_HALF_UP, "ceil": ROUND_CEILING, "floor": ROUND_FLOOR}[modo]

    def aplicar(args: tuple[Any, ...], _estado: Estado) -> object:
        aridad(nombre, args, 1, 3)
        if args[0] is None:
            return None
        valor = num(nombre, args[0])
        paso = num(nombre, args[1]) if len(args) >= 2 else Decimal(1)
        desplazamiento = num(nombre, args[2]) if len(args) == 3 else Decimal(0)
        if paso <= 0:
            raise SimuladorNoSoporta(f"{nombre}() con paso no positivo")
        cociente = ((valor - desplazamiento) / paso).to_integral_value(rounding=redondeo)
        return desplazamiento + paso * cociente

    return aplicar


def _mod(args: tuple[Any, ...], _estado: Estado) -> object:
    aridad("mod", args, 2, 2)
    if args[0] is None or args[1] is None:
        return None
    dividendo, divisor = num("mod", args[0]), num("mod", args[1])
    if dividendo != dividendo.to_integral_value() or divisor != divisor.to_integral_value():
        raise SimuladorNoSoporta("mod() con argumentos no enteros")
    if divisor == 0:
        raise SimuladorNoSoporta("mod() con divisor cero: sin página verificada")
    magnitud = abs(divisor)
    return dividendo - magnitud * (dividendo / magnitud).to_integral_value(rounding=ROUND_FLOOR)


def _signo(valor: Decimal) -> Decimal:
    return Decimal(1 if valor > 0 else -1 if valor < 0 else 0)


def _raiz(valor: Decimal) -> Decimal:
    if valor < 0:
        raise SimuladorNoSoporta("sqrt() de un número negativo: sin resultado verificado")
    return Decimal(repr(math.sqrt(float(valor))))


def _exponencial(valor: Decimal) -> Decimal:
    return Decimal(repr(math.exp(float(valor))))


FUNCIONES_NUMERO: dict[str, Funcion] = {
    "round": _multiplo("round", "round"),
    "ceil": _multiplo("ceil", "ceil"),
    "floor": _multiplo("floor", "floor"),
    "mod": _mod,
    "sign": numerico_unario("sign", _signo),
    "fabs": numerico_unario("fabs", abs),
    "sqrt": numerico_unario("sqrt", _raiz),
    "exp": numerico_unario("exp", _exponencial),
}
