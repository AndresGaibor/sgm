# Proposal

## Why

El corpus contiene un caso simple para cada una de `YEAR`, `MONTH`, `DAY` y `QTR` que el traductor todavía deja pendiente. Qlik documenta funciones de componentes de fecha que permiten producir candidatos en campos calculados, pero se debe conservar el ajuste de serial SAS y dejar visibles los límites de tipo y valor dual.

## What Changes

- Mapear llamadas de un argumento con campo simple: `YEAR`, `MONTH`, `DAY` y `QTR`.
- Ajustar cada fecha SAS al serial Qlik con 21916; traducir `QTR` como `Ceil(Month(fecha_qlik) / 3)`.
- Mantener los nodos parciales y registrar límites de tipos, missing/NULL, interpretación dual y ejecución.
- Mantener `WEEKDAY`, `DATEPART`, `TODAY`, `DATE` y argumentos complejos pendientes.
- Medir el efecto diferencial en los 388 casos del corpus.

## Historias de usuario

### Historia: extraer componentes calendario de una fecha SAS

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir extracciones escalares de año, mes, día y trimestre sobre una fecha SAS, para producir campos calculados Qlik con el serial ajustado y los límites de equivalencia visibles.

- Criterio: `YEAR`, `MONTH`, `DAY` y `QTR` sobre un identificador simple emiten un candidato Qlik con el serial ajustado y conservan la asignación fuente, evidencia y estado parcial.
- Criterio: expresiones compuestas, anidadas y otras funciones calendario no se incluyen en el nuevo patrón.
- Criterio: se advierten los tipos y semántica de missing/NULL; la salida dual de `MONTH` tampoco se declara equivalente como texto.
- Criterio: `WEEKDAY` permanece pendiente por diferencias de numeración y convenciones entre SAS y Qlik.

## Capabilities

### New Capabilities

- `sas-date-components`: cubre la extracción de año, mes, día y trimestre desde una fecha SAS simple.

### Modified Capabilities

- Ninguna.

## Impact

- Afecta el reconocedor Qlik de expresiones, las pruebas, el catálogo de equivalencias y `PROGRESS.md`.
- Reutiliza `Calculate fields` y el serializador existentes; no agrega dependencias, no conecta al tenant y no cambia el backend Talend.
