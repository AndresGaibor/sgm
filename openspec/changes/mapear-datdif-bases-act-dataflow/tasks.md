# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir prueba RED de las tres bases ACT y rechazar `30/360`, base dinámica y argumento compuesto.
- [x] 1.2 Probar que una base ACT genera `Calculate fields` y se serializa en `.dfw` local.

## 2. Implementación y medición

- [x] 2.1 Mapear las tres bases a la diferencia de seriales; mantener el estado parcial y límites.
- [x] 2.2 Comparar los 388 casos con el commit base y comprobar casos ganados y cero regresiones.

## 3. Documentación y cierre

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia, límites y métricas.
- [x] 3.2 Ejecutar OpenSpec estricto, `git diff --check` y `uv run python tools/ci.py`.
- [x] 3.3 Verificar rama/staging y preparar el commit local `hito 345: mapear datdif bases act`.
