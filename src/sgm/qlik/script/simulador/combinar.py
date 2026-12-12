"""Combinación de tablas de LOAD: JOIN y CONCATENATE.

Referencias: `join.md` (sin tipo, JOIN es OUTER; LEFT conserva la tabla destino; INNER solo los
emparejados), `concatenate.md` y `concatenate-tables.md` (concatenación por nombre de campo).
Sin campos comunes, el JOIN es producto cartesiano. Las claves con NULL nunca emparejan
(`null-value-handling.md`).
"""

from __future__ import annotations

from .errores import SimuladorNoSoporta
from .tablas import Tabla


def unir(izquierda: Tabla, derecha: Tabla, tipo: str) -> Tabla:
    """Resultado de JOIN `OUTER`, `LEFT`, `RIGHT` o `INNER`. Columnas: izquierda + nuevas."""
    pos_izq = {columna.lower(): i for i, columna in enumerate(izquierda.columnas)}
    pos_der = {columna.lower(): i for i, columna in enumerate(derecha.columnas)}
    comunes = [columna for columna in izquierda.columnas if columna.lower() in pos_der]
    claves_izq = [pos_izq[columna.lower()] for columna in comunes]
    claves_der = [pos_der[columna.lower()] for columna in comunes]
    solo_der = [i for i, columna in enumerate(derecha.columnas) if columna.lower() not in pos_izq]

    indice: dict[tuple, list[int]] = {}
    for j, fila in enumerate(derecha.filas):
        clave = tuple(fila[i] for i in claves_der)
        if None not in clave:
            indice.setdefault(clave, []).append(j)

    emparejadas: set[int] = set()
    relleno = (None,) * len(solo_der)
    filas: list[tuple] = []
    for fila in izquierda.filas:
        clave = tuple(fila[i] for i in claves_izq)
        candidatas = indice.get(clave, []) if None not in clave else []
        if candidatas:
            for j in candidatas:
                emparejadas.add(j)
                filas.append(fila + tuple(derecha.filas[j][i] for i in solo_der))
        elif tipo in ("LEFT", "OUTER"):
            filas.append(fila + relleno)

    if tipo in ("RIGHT", "OUTER"):
        for j, fila_der in enumerate(derecha.filas):
            if j in emparejadas:
                continue
            base: list[str | None] = [None] * len(izquierda.columnas)
            for i_izq, i_der in zip(claves_izq, claves_der, strict=True):
                base[i_izq] = fila_der[i_der]
            filas.append(tuple(base) + tuple(fila_der[i] for i in solo_der))

    columnas = izquierda.columnas + tuple(derecha.columnas[i] for i in solo_der)
    return Tabla(columnas, filas)


def concatenar(base: Tabla, nueva: Tabla) -> Tabla:
    """Añade `nueva` a `base` alineando por nombre; las columnas de `base` faltantes son NULL."""
    nombres_base = {columna.lower() for columna in base.columnas}
    extra = [columna for columna in nueva.columnas if columna.lower() not in nombres_base]
    if extra:
        raise SimuladorNoSoporta(f"CONCATENATE con campos que no existen en el destino: {extra}")
    pos_nueva = {columna.lower(): i for i, columna in enumerate(nueva.columnas)}
    mapa = [pos_nueva.get(columna.lower()) for columna in base.columnas]
    filas = list(base.filas)
    for fila in nueva.filas:
        filas.append(tuple(fila[m] if m is not None else None for m in mapa))
    return Tabla(base.columnas, filas)


def concatenar_auto(base: Tabla, nueva: Tabla) -> Tabla:
    """Auto-concatenación: solo con el mismo conjunto de campos (sin página verificada para más)."""
    if {c.lower() for c in base.columnas} != {c.lower() for c in nueva.columnas}:
        raise SimuladorNoSoporta("auto-concatenación con campos distintos: sin página verificada")
    return concatenar(base, nueva)
