# Design

## Context

El reconocedor ya convierte listas ASCII en `PurgeChar` y limita otros modificadores de `COMPRESS`. SAS `I` ignora mayúsculas/minúsculas de los caracteres listados (LEFUNCTIONSREF pp. 588–589). Qlik documenta `PurgeChar(text, remove_chars)` como exclusión literal de los caracteres de la lista; sus ejemplos muestran coincidencia sensible a mayúsculas. `PurgeChar` está permitido en campos calculados.

## Goals / Non-Goals

**Goals:** aceptar solo un campo simple, lista literal ASCII imprimible no vacía y modificador `I` aislado.

**Non-Goals:** modificadores `S`, `A`, `L`, `K` combinado con `I`, lista vacía, charset no SBCS, missing/NULL o equivalencia total.

## Decisions

- Expandir cada letra ASCII en su forma original y `swapcase`, deduplicando y conservando un orden determinista. Los caracteres no alfabéticos permanecen una vez.
- Emitir `PurgeChar` para conservar el caso original de los caracteres restantes; aplicar `Upper` a toda la entrada habría cambiado valores de salida.
- Dejar todo lo demás en la ruta pendiente existente.

## Risks / Trade-offs

- [El charset real de la entrada puede exceder SBCS] → lista ASCII imprimible, estado parcial y validación de charset aún requerida.
- [Qlik real puede diferir en missing/NULL o longitud de asignación SAS] → no certificar equivalencia completa.

## Ingeniería

El cambio se limita a `src/sgm/qlik_dataflow_basic.py` y sus consumidores actuales; no toca `src/sgm/backend_talend/` ni añade dependencias.

## Pruebas

TDD para expansión de una y varias letras, preservación del caso restante y rechazo de lista vacía, no ASCII, argumentos compuestos y modificadores distintos/combinados. Medir los 388 casos contra Hito 341 y ejecutar `uv run python tools/ci.py`.
