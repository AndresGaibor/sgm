# Tasks

## 1. Pruebas primero

- [x] 1.1 Añadir pruebas rojas de `INT` positivo/negativo, valor cerca de entero, `TRANSLATE` simple y rechazos de solapamiento/argumentos compuestos; confirmar fallo antes de implementar.

## 2. Implementación, corpus y documentación

- [x] 2.1 Implementar las dos expresiones acotadas y comprobar sus pruebas focales y serialización local.
- [x] 2.2 Reproducir el conteo de los 388 casos y verificar los oráculos individuales; registrar omisiones K06.
- [x] 2.3 Documentar páginas SAS, funciones Qlik, subconjuntos, riesgos y métricas en el catálogo.
- [x] 2.4 Registrar Hito 365 en `PROGRESS.md` y comprobar los conteos estructurales.

## 3. Cierre

- [x] 3.1 Ejecutar Ruff, `tools/ci.py`, OpenSpec estricto y `git diff --check`; confirmar el informe verde.

## Workflow follow-up

- Crear commit local `hito 365: mapear int y translate acotados` en la rama aislada; no hacer push.
- Archivar el change después del cierre integral.
