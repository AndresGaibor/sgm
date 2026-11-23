# Plan: Resolver `DROP` y `RENAME` con esquema

**Goal:** Traducir `SELECT DROP` y `RENAME` a `Select fields` cuando el esquema de entrada está demostrado y completo, y hacer que el `.dfw` local preserve todas las columnas requeridas.

**Architecture:** Extender el mapeo Qlik para pasar el esquema inmediato a operaciones directas y a pasos lineales del `map`; propagar nombres solo por transformaciones cuyo efecto en columnas está explícito. La configuración final sigue usando el serializador de `.dfw` existente.

**Tech stack:** Python existente, `pytest`, OpenSpec. Sin dependencias nuevas.

**Spec:** `docs/superpowers/specs/2026-11-23-qlik-dataflow-schema-select-design.md`.

## Tareas

### 1. Pruebas (RED)

- [x] Cubrir `drop` con esquema conocido: conserva todos los campos salvo los descartados, en orden demostrado.
- [x] Cubrir `rename` con esquema conocido: conserva campos no renombrados y serializa la salida a selectores completos.
- [x] Cubrir cadena `rename → drop` dentro de `map.steps` usando el esquema del predecesor.
- [x] Mantener pendiente `drop` y `rename` cuando falta esquema, hay nombres desconocidos, ambiguos o colisiones.

### 2. Implementación mínima

- [x] Pasar esquema de entrada a `select` y `rename` directos.
- [x] Propagar nombres de columnas por `rename`, `select keep/drop` lineales; invalidar el conocimiento del esquema si un paso no conserva forma conocida.
- [x] Actualizar el catálogo para la nueva cobertura y para reflejar `.dfw` local sintético.
- [x] Ejecutar pruebas focales y serializar/validar un `.dfw` local de ejemplo.

### 3. Cierre Hito 310

- [x] Ejecutar suite completa, Ruff, OpenSpec estricto y CI.
- [x] Actualizar `PROGRESS.md`, cerrar tareas OpenSpec y crear commit local `hito 310: resolver select drop y rename con esquema`.
