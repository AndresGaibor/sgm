# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir pruebas para `REPEAT(campo,0/2)` y rechazos de contador negativo, decimal/dinámico y campo compuesto; verificar que las aceptadas fallen antes del cambio y que las negativas sigan pendientes.

## 2. Implementación

- [x] 2.1 Añadir el patrón acotado en el traductor y verificar la prueba focal junto con referencias de campo, estado parcial y evidencia.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites, hito 339 y medición diferencial reproducida en los 388 casos.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; verificar que ambas terminen en verde.
- [x] 4.2 Confirmar rama/árbol aislado, registrar un commit local `hito 339: mapear repeat acotado` y verificar el commit con `git status` y `git log -1`.
