# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir pruebas para DATA step real `RENAME` + `KEEP`, `select drop` sin esquema, paso interno pendiente, ramas y no mutación; ejecutar `uv run python -m pytest -q tests/unit/test_qlik_dataflow.py` y confirmar RED antes del adaptador.

## 2. Implementación

- [x] 2.1 Expandir `map.steps` lineales a nodos DataFlow, mapear `select`/`rename` a `Select fields`, conservar pasos pendientes y remapear aristas externas/internas; ejecutar la prueba dirigida y confirmar GREEN.

## 3. Documentación

- [x] 3.1 Actualizar el catálogo de equivalencias y registrar Hito 298 en `PROGRESS.md`, con límites, métricas y resultados de pruebas.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py` sobre el árbol final.
- [x] 4.2 Ejecutar `uv run python tools/validacion.py estado` y crear el commit local `hito 298: traducir select y rename a DataFlow`; no hacer push ni alterar otras ramas.
