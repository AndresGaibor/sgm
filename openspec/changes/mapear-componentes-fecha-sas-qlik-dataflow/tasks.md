# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir pruebas RED de `YEAR`, `MONTH`, `DAY` y `QTR` sobre un campo simple; confirmar que hoy quedan pendientes.
- [x] 1.2 Añadir regresiones para argumentos compuestos/anidados y `WEEKDAY`; comprobar que no entran al subconjunto nuevo.

## 2. Implementación

- [x] 2.1 Emitir extracción de año/mes/día y fórmula numérica de trimestre con offset; verificar estado parcial, asignación y notas.
- [x] 2.2 Comparar serialización local en los 388 casos antes/después; confirmar casos nuevos y ausencia de regresiones.

## 3. Documentación

- [x] 3.1 Añadir evidencia oficial, límites y conteos exactos al catálogo y `PROGRESS.md`; verificar porcentaje.

## 4. Cierre

- [x] 4.1 Correr `uv run ruff check .` y `uv run python tools/ci.py`; ambos deben terminar verdes.
- [x] 4.2 Ejecutar `uv run python tools/validacion.py estado`, validar OpenSpec y crear el commit `hito 336: mapear componentes de fecha`; verificar rama y árbol limpio.
