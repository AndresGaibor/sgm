# Proposal

## Historias de usuario

### Como persona que migra SAS a Qlik DataFlow, quiero traducir `COALESCEC(campo, literal)` cuando el literal es texto explícito, para usar valores predeterminados de una forma segura y frecuente.

- Un campo simple seguido por un literal ASCII imprimible no vacío genera un `Calculate fields` Qlik.
- El literal solo se usa cuando el campo es NULL, vacío o solo espacios; el valor no missing se devuelve intacto.
- Literales vacíos, comillas embebidas, campos/expresiones compuestas y otros órdenes siguen pendientes.
- El resultado mantiene estado parcial por tipos y longitud de salida sin verificar.

## Why

El análisis del corpus encontró `COALESCEC(CIUDAD, 'SIN CIUDAD')` con tipo texto documentado y tres clases de datos: vacío, solo espacios y valor presente. La semántica SAS de primer argumento no missing y las funciones Qlik permitidas permiten una traducción acotada.

## What Changes

- Extender el mapeo existente de `COALESCEC` para un campo simple y un fallback literal no vacío ASCII imprimible.
- Mantener formas adicionales pendientes y registrar el caso nuevo en la métrica del corpus.
- No emitir `.dfw` importable ni conectarse al tenant; no modificar Talend.

## Acceptance

- `COALESCEC(CIUDAD, 'SIN CIUDAD')` conserva `CIUDAD` si tiene contenido y usa el literal para NULL, vacío o solo espacios.
- Las formas que necesitan escape de comillas u otros patrones siguen pendientes.
- El nodo conserva asignación fuente, estado parcial y notas de tipo/longitud.

## Capacidades

- `qlik-dataflow-derive-coalescec-literal`: historia de traducción del valor de respaldo literal.
