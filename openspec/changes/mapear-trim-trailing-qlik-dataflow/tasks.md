# Tasks

## 1. Pruebas (TDD)

- [x] 1.1 Probar `TRIM(campo)` como `RTrim([campo])` parcial con evidencia y rechazar concatenación/argumento compuesto; verificar rojo antes de cambiar el traductor.

## 2. Implementación

- [x] 2.1 Añadir el mapeo unario acotado y comprobar que `STRIP` conserve su traducción existente y las pruebas focales pasen.

## 3. Documentación

- [x] 3.1 Actualizar catálogo y `PROGRESS.md` con fuentes, límites, hito 340 y diferencial del corpus de 388 casos.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run python tools/ci.py` sobre el árbol final staged y verificar suite, Ruff, cruces, oráculo y tablero.
- [x] 4.2 Verificar rama `feature/sgm-sas-to-qlik-dataflow`, registrar commit local `hito 340: mapear trim trailing` y confirmar árbol limpio.
