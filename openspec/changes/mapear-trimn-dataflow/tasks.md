# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir caso simple que espere `RTrim([campo])` parcial y comprobar que falla antes del cambio; la prueba roja confirma el comportamiento inicial.
- [x] 1.2 Añadir rechazo de argumento compuesto y serialización del nodo como `calculate-fields`; ambas pruebas focales pasan.

## 2. Implementación

- [x] 2.1 Permitir `TRIMN` de campo simple en el conversor de texto, reutilizando `RTrim`; las pruebas focales pasan.
- [x] 2.2 Añadir nota específica de missing/NULL y longitud SAS; comprobar que el estado permanece parcial.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia SAS/Qlik y resultado medido en los 388 casos.

## 4. Cierre

- [x] 4.1 Ejecutar Ruff, CI integral, OpenSpec estricto y `git diff --check`; anotar resultados.
- [x] 4.2 Revisar staging, crear commit local `hito 363: mapear trimn simple a dataflow` y verificar rama/árbol.
