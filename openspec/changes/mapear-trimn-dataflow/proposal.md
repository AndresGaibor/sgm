# Proposal

## Why

El corpus aún tiene una asignación `TRIMN(campo_simple)` pendiente, aunque SAS documenta que elimina blancos finales y devuelve longitud cero para una cadena en blanco. Qlik `RTrim` realiza el recorte final y está permitido en `Calculate fields`.

## What Changes

- Mapear solo `TRIMN` con argumento identificador simple a `RTrim`.
- Conservar el estado parcial por diferencias posibles entre missing/NULL, cadena vacía, longitudes SAS y la representación del conector.
- Mantener pendientes los argumentos compuestos y anidados.

## Historias de usuario

### Historia: traducir TRIMN simple

Como usuario del traductor SAS a Qlik DataFlow, quiero traducir `TRIMN(campo_simple)` a una función Qlik que retire blancos finales, para evitar pendientes cuando la forma es directa y está documentada.

**Criterios de aceptación:**

- `TRIMN` de un identificador simple produce `Calculate fields` con `RTrim([campo])` y estado parcial.
- Los argumentos compuestos permanecen pendientes.
- El resultado declara que missing/NULL, longitud y comportamiento del conector necesitan validación.

## Capabilities

### New Capabilities

- `sas-to-qlik-dataflow`: cubre el mapeo acotado de `TRIMN` a `Calculate fields`. Cubre la historia «traducir TRIMN simple».

### Modified Capabilities

Ninguna.

## Impact

- Código: conversor de expresiones DataFlow y pruebas unitarias.
- Documentación: catálogo SAS→DataFlow y `PROGRESS.md`.
- Sin dependencias, acceso a tenant ni cambios a Talend.
