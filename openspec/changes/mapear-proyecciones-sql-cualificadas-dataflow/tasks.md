# Tasks

## 1. Pruebas (TDD primero)

- [x] 1.1 Añadir prueba positiva con calificador coincidente sin distinguir mayúsculas y negativa con otro calificador; confirmar el fallo inicial de la positiva.
- [x] 1.2 Añadir prueba de serialización del campo cualificado y alias como `field-selector`; verificar la configuración emitida.

## 2. Implementación

- [x] 2.1 Resolver `dataset.campo` solo si el calificador coincide con el dataset de la única lectura; comprobar tests focales.
- [x] 2.2 Reutilizar `Select fields`, conservar alias y estado parcial; validar el archivo `.dfw` emitido por el adaptador local.
- [x] 2.3 Medir serialización local y L4 en los 388 casos; confirmar que no disminuye la línea base.

## 3. Documentación

- [x] 3.1 Actualizar el catálogo y `PROGRESS.md` con evidencia SAS/Qlik, límites y métricas; revisar las cifras contra la ejecución local.

## 4. Cierre

- [x] 4.1 Ejecutar `uv run ruff check .`, `uv run python tools/ci.py`, OpenSpec estricto y `git diff --check`; registrar cada resultado en `PROGRESS.md`.
- [x] 4.2 Revisar el staging para incluir solo archivos del hito, crear commit `hito 361: mapear proyecciones sql cualificadas` y comprobar rama/árbol finales.
