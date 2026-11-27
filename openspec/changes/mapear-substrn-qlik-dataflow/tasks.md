# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba RED para `SUBSTRN` con campo y enteros positivos; confirmar estado pendiente actual.
- [x] 1.2 Añadir rechazos para posición/longitud no positivas, omisión y argumentos compuestos.

## 2. Implementación

- [x] 2.1 Ampliar el reconocedor existente para `SUBSTRN` acotado; verificar salida Mid, evidencia, asignación y estado parcial.
- [x] 2.2 Comparar los mismos 388 casos y comprobar casos agregados y ausencia de regresiones.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con referencias, límites y porcentaje reproducido.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; comprobar ambos verdes.
- [x] 4.2 Validar `validacion.py estado` y OpenSpec, crear commit `hito 337: mapear substrn acotado` y verificar rama/árbol limpio.
