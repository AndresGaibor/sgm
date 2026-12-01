# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir RED para `ACT/360` y `ACT/365`; rechazar `ACT/ACT`, `30/360`, `AGE`, base omitida/dinámica.
- [x] 1.2 Verificar parcial, evidencia, límites y serialización local.

## 2. Implementación y medición

- [x] 2.1 Mapear las dos bases fijas a diferencia de seriales dividida por el denominador.
- [x] 2.2 Comparar 388 casos contra Hito 346; comprobar dos casos ganados y cero regresiones.

## 3. Documentación y cierre

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites y métricas.
- [x] 3.2 Ejecutar OpenSpec estricto, `git diff --check` y `uv run python tools/ci.py`.
- [x] 3.3 Verificar rama aislada, staging acotado y mensaje `hito 347: mapear yrdif act360 act365` antes del commit.
