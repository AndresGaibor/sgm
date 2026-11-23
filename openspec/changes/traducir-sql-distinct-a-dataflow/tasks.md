# Tareas

## Pruebas
- [x] Añadir primero una prueba de integración fallida para `SELECT DISTINCT` explícito y asegurar que `NODUPKEY` sigue pendiente.
- [x] Comprobar que `SELECT DISTINCT *` y una expresión permanecen pendientes.

## Implementación
- [x] Reconocer en el adaptador la procedencia SQL y la proyección de identidades existente sin cambiar el lowering compartido.
- [x] Mapear solo una entrada con nombres simples únicos a `Select fields` con `Distinct`, estado parcial.
- [x] Mantener fuera del subconjunto las formas PROC SORT y proyecciones complejas.

## Documentación y cierre
- [x] Actualizar el catálogo SAS→DataFlow con evidencia oficial y límites.
- [x] Validar OpenSpec, Ruff y CI integral; actualizar `PROGRESS.md` y crear commit local del hito.
