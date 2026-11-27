# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba RED parametrizada para las siete funciones con campo simple y estado parcial; confirmar que hoy quedan pendientes.
- [x] 1.2 Añadir regresiones para anidamiento, argumento compuesto y función fuera del subconjunto; verificar que no se amplía la gramática.

## 2. Implementación

- [x] 2.1 Añadir la tabla cerrada de nombres SAS→Qlik y mapear solo llamadas unarias sobre identificadores; verificar las pruebas focales.
- [x] 2.2 Medir en los 388 casos qué `.dfw` nuevos se serializan y verificar ausencia de regresiones.

## 3. Documentación

- [x] 3.1 Actualizar catálogo SAS→DataFlow y `PROGRESS.md` con evidencia, límites y conteos exactos; verificar que el estado semántico siga parcial.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; registrar resultados satisfactorios.
- [x] 4.2 Verificar staging/árbol y crear commit local `hito 334: mapear funciones unarias`; comprobar rama y limpieza.
