# Tasks

## 1. Pruebas TDD

- [x] 1.1 Añadir pruebas para los resultados exactos de `A` y `L`, estado/evidencia y rechazos; ejecutar la prueba focal y confirmar RED.

## 2. Implementación y documentación

- [x] 2.1 Aceptar solo lista vacía y modificador aislado `A` o `L`; comprobar las pruebas nuevas y las formas previas de `COMPRESS`.
- [x] 2.2 Medir los 388 casos y actualizar catálogo y `PROGRESS.md` con el diferencial real; verificar los dos casos ganados y cero regresiones.

## 3. Cierre

- [x] 3.1 Ejecutar `openspec validate --strict`, `git diff --check` y `uv run python tools/ci.py`; confirmar todo verde.
- [x] 3.2 Confirmar rama aislada, staging exacto y mensaje `hito 343: mapear compress a l ascii`; comprobar `git status` antes del commit local.
