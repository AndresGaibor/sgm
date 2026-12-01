# Tasks

## 1. Pruebas primero (TDD)

- [x] 1.1 Añadir RED para ACT/ACT de 24 años, cruce 2023–2024, orden inverso, parcialidad y límites; ejecutar pytest focal.
- [x] 1.2 Probar serialización local `.dfw` de la expresión `Calculate fields` ACT/ACT.

## 2. Implementación

- [x] 2.1 Renderizar ACT/ACT por años comunes/bisiestos y conectarlo a derive, manteniendo otras bases pendientes; inspeccionar el diff.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con páginas SAS/Qlik, medición diferencial y límites; verificar referencias.

## 4. Cierre

- [x] 4.1 Ejecutar Ruff, pytest y `uv run python tools/ci.py`; confirmar métricas y cero regresiones.
- [x] 4.2 Confirmar rama/árbol limpio y crear commit local `hito 349: mapear yrdif act act`; no hacer push.
