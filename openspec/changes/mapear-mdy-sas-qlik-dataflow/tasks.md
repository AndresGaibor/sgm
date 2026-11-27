# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba RED del `MDY` acotado y verificar que falla mientras la expresión se conserva como `Pending:derive`.
- [x] 1.2 Añadir regresiones para año corto/dinámico, argumentos compuestos y funciones anidadas; verificar que siguen pendientes.

## 2. Implementación

- [x] 2.1 Mapear `MDY(campo, campo, año 1000..9999)` con `MakeDate` y ajuste serial; verificar pruebas focales, estado parcial, evidencia y notas de límites.
- [x] 2.2 Medir el conjunto `.dfw` serializable antes/después en los mismos 388 casos y verificar que no hay regresiones.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con citas, límites y métrica reproducible; verificar el total y porcentaje calculados.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; verificar que ambos finalizan sin errores.
- [x] 4.2 Verificar el árbol y change OpenSpec, ejecutar `uv run python tools/validacion.py estado` y crear el commit local `hito 335: mapear mdy acotado`; verificar rama y limpieza.
