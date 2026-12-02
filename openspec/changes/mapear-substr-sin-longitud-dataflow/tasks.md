# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Añadir prueba para `SUBSTR(campo, posición)` positiva, comprobar el fallo antes de tocar producción y conservar los límites de `SUBSTRN`.

## 2. Implementación

- [x] 2.1 Emitir `Mid([campo], posición)` solo para `SUBSTR` sin longitud y mantener el estado parcial.

## 3. Documentación y medida

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con evidencia y métrica reproducida sobre 388 casos.

## 4. Cierre

- [x] 4.1 Ejecutar suite, Ruff, CI integral y OpenSpec estricto sobre el árbol final.
- [x] 4.2 Crear el commit local del Hito 355 en la rama aislada; no hacer push.
