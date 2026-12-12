"""Expresiones del control (`sgm.control.modelo`) traducidas a Java para los Jobs de Talend.

Un valor o condición sin equivalente lanza `_NoSoportado`; `desde_control` lo convierte en un
`PendienteMigracion` con el código de esa excepción.
"""

from __future__ import annotationsfrom sgm.control.modelo import Bin, Call, Expr, Lit, Not, Plantilla, Varfrom sgm.talend_item.jobs_diseno import javaNO_SOPORTADO_EXPR = "P-CONTROL-EXPR"


class _NoSoportado(Exception):
    """Nodo del control que no tiene equivalente en Talend; se convierte en pendiente."""

    def __init__(self, codigo: str, motivo: str, linea: int | None) -> None:
        super().__init__(motivo)
        self.codigo = codigo
        self.motivo = motivo
        self.linea = linea


def _texto_java(expr: Expr | Plantilla) -> str:
    """Expresión Java de tipo String para un valor de `%let` o de un Plantilla."""
    if isinstance(expr, Plantilla):
        partes = [
            java(p) if isinstance(p, str) else f'String.valueOf(globalMap.get("{p.name}"))'
            for p in expr.partes
        ]
        return " + ".join(partes) if partes else '""'
    if isinstance(expr, Lit):
        return java("" if expr.value is None else str(expr.value))
    if isinstance(expr, Var):
        return f'String.valueOf(globalMap.get("{expr.name}"))'
    if isinstance(expr, Bin) and expr.op == "||":
        return f"({_texto_java(expr.left)} + {_texto_java(expr.right)})"
    raise _NoSoportado(NO_SOPORTADO_EXPR, f"valor no soportado: {type(expr).__name__}", None)


def _cadena_comparable(expr: Expr) -> str:
    """Valor de una expresión como String sin blancos finales (SAS ignora blancos finales)."""
    return f"({_texto_java(expr)}).trim()"


def _condicion_java(expr: Expr) -> str:
    """Expresión booleana Java para la condición de un `Si`."""
    if isinstance(expr, Bin) and expr.op in ("=", "<>"):
        igual = f"{_cadena_comparable(expr.left)}.equals({_cadena_comparable(expr.right)})"
        return igual if expr.op == "=" else f"!{igual}"
    if isinstance(expr, Bin) and expr.op in ("AND", "OR"):
        operador = "&&" if expr.op == "AND" else "||"
        return f"({_condicion_java(expr.left)}) {operador} ({_condicion_java(expr.right)})"
    if isinstance(expr, Not):
        return f"!({_condicion_java(expr.e)})"
    raise _NoSoportado(NO_SOPORTADO_EXPR, f"condición no soportada: {type(expr).__name__}", None)


def _usa_variable(valor: Expr | Plantilla) -> bool:
    if isinstance(valor, Var):
        return True
    if isinstance(valor, Plantilla):
        return any(isinstance(p, Var) for p in valor.partes)
    if isinstance(valor, Bin):
        return _usa_variable(valor.left) or _usa_variable(valor.right)
    return isinstance(valor, Call)
