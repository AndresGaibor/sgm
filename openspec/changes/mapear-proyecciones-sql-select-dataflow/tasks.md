# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba RED de proyección SQL simple con selección ordenada y alias; verificar que falla porque hoy queda `Pending:derive`.
- [x] 1.2 Añadir regresiones para expresiones calculadas, nombres repetidos, entrada que no sea una única lectura, asignación DATA step y grafo IR sin mutación; verificar los estados/nodos esperados.
- [x] 1.3 Añadir verificación de serialización local del nodo como `field-selector`; ejecutar las pruebas focales y confirmar que pasan tras la implementación.

## 2. Implementación

- [x] 2.1 Implementar el reconocimiento acotado de proyección `PROC SQL` y emisión de `Select fields` con `pairs` solo para alias simples; verificar la suite focal.
- [x] 2.2 Medir los 388 programas del corpus; verificar que aumenta el conteo serializable sin regresiones ni configuración nueva inválida.

## 3. Documentación

- [x] 3.1 Actualizar el catálogo SAS→DataFlow y `PROGRESS.md` con alcance, límites, evidencia, resultado de CI y conteos medidos; verificar coherencia con el código.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; registrar salidas satisfactorias.
- [x] 4.2 Verificar árbol/índice de staging y crear commit local `hito 333: mapear proyecciones sql`; comprobar rama y árbol final sin tocar `main` ni Talend.
