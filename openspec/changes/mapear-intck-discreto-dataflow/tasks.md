# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir prueba RED de los cuatro intervalos y rechazar método continuo, `qtr`, intervalo modificado y argumentos compuestos.
- [x] 1.2 Verificar el estado parcial, evidencia, notas de límites y serialización local de `week`.

## 2. Implementación y medición

- [x] 2.1 Mapear el método discreto por omisión para day/week/month/year con los límites documentados.
- [x] 2.2 Comparar los 388 casos contra el commit base; verificar cuatro casos nuevos y cero regresiones.

## 3. Documentación y cierre

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites y métricas.
- [x] 3.2 Ejecutar OpenSpec estricto, `git diff --check` y `uv run python tools/ci.py`.
- [x] 3.3 Verificar rama aislada, staging acotado y mensaje `hito 346: mapear intck discreto` antes del commit.
