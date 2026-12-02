# Tasks

## 1. Pruebas primero

- [x] 1.1 Añadir pruebas rojas para `IFN`/`IFC` de tres y cuatro argumentos simples, rechazo de argumentos compuestos y estado parcial; verificar con las pruebas focales.

## 2. Implementación y pruebas

- [x] 2.1 Implementar el mapeo acotado en asignaciones ordinarias y comprobar expresiones y pendientes con las pruebas focales.
- [x] 2.2 Confirmar serialización local de los cuatro casos L4 y correr el oráculo de los casos; anotar omisiones.
- [x] 2.3 Actualizar catálogo de equivalencias con páginas SAS y documentación Qlik y verificar referencias.

## 3. Registro y cierre

- [x] 3.1 Registrar Hito 364 en `PROGRESS.md`, porcentaje y límites; verificar conteos contra el corpus.
- [x] 3.2 Ejecutar `uv run ruff check .`, `uv run python tools/ci.py`, validación estricta OpenSpec y `git diff --check`; verificar el informe de cierre en verde.

## Workflow follow-up

- Revisar y archivar el change después de la verificación integral.
- Crear commit local `hito 364: mapear ifn e ifc acotados` después del cierre integral.
