# Tasks

## 1. Pruebas TDD

- [x] 1.1 Probar conteos sensibles e insensibles al caso y formas rechazadas; ejecutar la prueba focal y confirmar RED.

## 2. Implementación y documentación

- [x] 2.1 Mapear solo `COUNT(campo, literal_ASCII_no_vacío)` y `COUNT(campo, literal_ASCII_no_vacío, 'i')`; comprobar las formas previas.
- [x] 2.2 Medir 388 casos y actualizar catálogo y `PROGRESS.md`; comprobar los casos ganados y cero regresiones.

## 3. Cierre

- [x] 3.1 Ejecutar OpenSpec estricto, `git diff --check` y `uv run python tools/ci.py`; confirmar todo verde.
- [x] 3.2 Confirmar rama aislada, staging y mensaje `hito 344: mapear count substring` antes del commit local.
