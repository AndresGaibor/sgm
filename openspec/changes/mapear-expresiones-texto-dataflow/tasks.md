# Tasks

## 1. Pruebas e implementación

- [x] 1.1 Añadir casos RED para `IN`/`NOT IN` y comprobar que quedan pendientes.
- [x] 1.2 Mapear pertenencia de texto con `Match` sensible a mayúsculas, `RTrim` y preservación de missing en `NOT IN`.
- [x] 1.3 Añadir casos RED de `LENGTH`/`LENGTHN`; mapearlos y dejar `LENGTHC` pendiente.
- [x] 1.4 Verificar estado parcial, notas de riesgo y serialización local.

## 2. Documentación y cierre

- [x] 2.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites y métricas.
- [x] 2.2 Ejecutar OpenSpec estricto, `git diff --check` y `uv run python tools/ci.py`.
- [x] 2.3 Verificar staging/aislamiento y crear commit local `hito 360: mapear expresiones texto dataflow`.
