# Proposal

## Why

El corpus mantiene dos asignaciones `INDEX` con campo simple y literal como pendientes. SAS y Qlik documentan búsqueda desde la izquierda, posición inicial basada en 1, resultado 0 cuando no existe y coincidencia sensible a mayúsculas.

## What Changes

- Traducir solo `INDEX(campo_simple, literal_ASCII_no_vacío)` a `Index([campo], 'literal')` como campo calculado parcial.
- Mantener pendientes los argumentos compuestos, dinámicos, vacíos o no ASCII.
- Registrar que missing/NULL, charset y ejecución real siguen por validar.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero mapear `INDEX` con campo y literal simples, para representar una búsqueda por primera coincidencia conservando sensibilidad a mayúsculas.

Criterios de aceptación:

- La forma simple emite `Index([campo], literal)` parcial.
- La forma no coincidente devuelve `0` según la función Qlik y la distinción entre mayúsculas se conserva.
- Formas fuera del subconjunto permanecen pendientes con evidencia.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y regula traducciones conservadoras de funciones de texto SAS.

### Modified Capabilities

- Ninguna.

## Impact

Cambio en el reconocedor de expresiones, pruebas unitarias, catálogo de equivalencias y `PROGRESS.md`; sin dependencias, cambios de contrato ni llamadas al tenant.
