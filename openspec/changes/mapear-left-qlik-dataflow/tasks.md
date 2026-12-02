# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Verificar que `LEFT(text)` queda `Pending:derive` antes del cambio y añadir expectativas de fórmula y estado parcial; la prueba roja confirma el fallo inicial.
- [x] 1.2 Añadir regresión para `LEFT(UPCASE(text))` que debe continuar pendiente; la prueba focal la mantiene pendiente.
- [x] 1.3 Añadir comprobación del procesador `calculate-fields` en el `.dfw` local y verificar la expresión serializada.

## 2. Implementación

- [x] 2.1 Mapear la llamada simple preservando el conteo de blancos con `LTrim`, `Len`, `Repeat` y `&`; verificar las pruebas focales.
- [x] 2.2 Añadir una nota de límites para tipo, blancos del conector y ejecución real; comprobar estado parcial.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con SAS LEFUNCTIONSREF pp. 1178–1179, fuentes oficiales Qlik, alcance y medición; comprobar las cifras sobre 388 casos.

## 4. Cierre

- [x] 4.1 Ejecutar Ruff, `uv run python tools/ci.py`, OpenSpec estricto y `git diff --check`; registrar resultados.
- [x] 4.2 Revisar staging, crear commit local `hito 362: mapear left simple a dataflow` y verificar la rama/árbol finales.
