# Tasks

## 1. Pruebas primero (TDD)

- [x] 1.1 Agregar casos RED para DATDIF/YRDIF 30/360, fechas invertidas, límites de argumentos y estado parcial; verificar con pytest focal.
- [x] 1.2 Verificar serialización `.dfw` de Calculate fields y expresión 30/360; confirmar con pytest focal.

## 2. Implementación

- [x] 2.1 Separar los módulos de expresiones y fechas sin cambiar las reglas previas; mapear DATDIF/YRDIF 30/360 e inspeccionar el diff.

## 3. Documentación

- [x] 3.1 Actualizar el catálogo y `PROGRESS.md` con evidencia, medición diferencial y límites; validar enlaces/páginas citadas.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .`, `uv run pytest -q` y `uv run python tools/ci.py`; revisar métricas y regresiones.
- [x] 4.2 Confirmar rama/árbol limpio y crear commit local `hito 348: mapear 30 360 sas`; no hacer push.
