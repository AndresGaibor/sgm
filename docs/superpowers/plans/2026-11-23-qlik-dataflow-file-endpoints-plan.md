# Plan: Mapear extremos SAS de archivo a DataFlow

**Goal:** Representar `read_file`/`write_file` como extremos Source/Target de DataFlow, permitiendo validar estructuralmente flujos de archivo sin fingir configuración de tenant.

**Architecture:** Extraer el reconocimiento y mapeo de nodos básicos a un módulo pequeño. Los extremos de archivo reutilizan el mismo serializador `.dfw` y sus placeholders `LOCAL_ONLY`.

**Tech stack:** Python existente, pytest, OpenSpec y `dataflow-local` local. Sin dependencias nuevas.

**Spec:** `docs/superpowers/specs/2026-11-23-qlik-dataflow-file-endpoints-design.md`.

## Tareas

### 1. Pruebas (RED)

- [ ] Cubrir `read_file`→`Source` y `write_file`→`Target`, conservando parámetros y estado pendiente.
- [ ] Cubrir un SAS de archivo con filtro simple y verificar el `.dfw` estructural local.
- [ ] Confirmar que rutas SAS no aparecen como recursos Qlik reales.

### 2. Implementación

- [ ] Extraer mapeo de nodos básicos para dejar módulos bajo 300 líneas.
- [ ] Añadir `read_file`/`write_file` como extremos pendientes con candidatos Source/Target.
- [ ] Actualizar catálogo, contrato OpenSpec y documentación de estados.
- [ ] Repetir la medición sobre los 388 casos y comparar DFW locales válidos.

### 3. Cierre Hito 311

- [ ] Ejecutar suite, Ruff, OpenSpec estricto y CI.
- [ ] Actualizar `PROGRESS.md` y crear commit local `hito 311: mapear extremos de archivo a dataflow`.
