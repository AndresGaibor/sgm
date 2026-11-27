# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba RED para `PUT(campo, Z2.)`; confirmar estado pendiente antes de la implementación.
- [x] 1.2 Añadir rechazos para otros formatos, anchos y argumentos compuestos.

## 2. Implementación

- [x] 2.1 Emitir `Num([campo], '00')` con evidencia y estado parcial; verificar límites.
- [x] 2.2 Comparar los 388 casos antes/después; registrar serializaciones nuevas y asignaciones candidatas no desbloqueantes.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites y porcentajes comprobados.

## 4. Cierre

- [x] 4.1 Ejecutar Ruff y `uv run python tools/ci.py`; verificar resultados verdes.
- [x] 4.2 Validar estado y OpenSpec, crear commit `hito 338: mapear put z2 acotado` y verificar rama limpia.
