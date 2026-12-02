# Proposal

## Why

El catálogo y el corpus identifican `LEFT(campo_simple)` como una operación textual frecuente que todavía queda pendiente. SAS conserva la longitud del argumento y mueve los blancos iniciales al final, por lo que la traducción debe preservar también esos blancos en Qlik.

## What Changes

- Mapear solo `LEFT` aplicado a un campo simple a una expresión Qlik que retire los blancos iniciales y los vuelva a agregar al final, manteniendo el largo observado del texto.
- Mantener el estado parcial porque el tratamiento de blancos y longitudes del conector debe comprobarse en DataFlow real.
- Mantener pendientes los argumentos compuestos y otras formas de `LEFT`.

## Historias de usuario

### Historia: traducir alineación izquierda de un campo

Como usuario del traductor SAS a Qlik DataFlow, quiero traducir `LEFT(campo_simple)` conservando la longitud y los blancos movidos, para que el valor textual no pierda los espacios que SAS coloca al final.

**Criterios de aceptación:**

- Una llamada a `LEFT` con un identificador simple produce `Calculate fields` y una expresión que retira los blancos iniciales, los agrega al final y conserva el orden de caracteres.
- Argumentos compuestos permanecen `Pending:derive`.
- La traducción queda parcial y declara que tipo, espacios del conector y ejecución requieren validación real.

## Capabilities

### New Capabilities

- `sas-to-qlik-dataflow`: cubre el mapeo de la función SAS `LEFT` a expresiones de campos calculados. Cubre la historia «traducir alineación izquierda de un campo».

### Modified Capabilities

Ninguna.

## Impact

- Código: conversor de expresiones Qlik y pruebas unitarias/DataFlow.
- Documentación: catálogo de equivalencias y `PROGRESS.md`.
- Sin dependencias, conexión a tenant ni cambios al backend Talend.
