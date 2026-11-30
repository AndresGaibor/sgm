# Proposal

## Why

El corpus tiene dos asignaciones pendientes de `COMPRESS` con el modificador SAS `I`. Qlik `PurgeChar` compara caracteres de manera sensible a mayúsculas; en una lista ASCII literal se puede conservar la semántica SAS expandiendo cada letra a sus variantes mayúscula y minúscula.

## What Changes

- Traducir solo `COMPRESS(campo_simple, literal_ASCII_no_vacío, 'i')` a `PurgeChar` con la lista ASCII expandida por caso.
- Mantener pendientes listas vacías, no ASCII, argumentos complejos, otros modificadores y combinaciones.
- Registrar estado parcial y límites de charset, missing/NULL y ejecución real.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero traducir `COMPRESS` con `I` y lista ASCII simple, para quitar los mismos caracteres sin importar su caso y preservar los demás caracteres originales.

Criterios de aceptación:

- `COMPRESS(campo,'a','i')` se convierte a `PurgeChar([campo], 'aA')` como candidato parcial.
- Variantes de mayúsculas/minúsculas se eliminan sin transformar el caso de los caracteres conservados.
- Otros modificadores y argumentos vacíos, dinámicos o no ASCII permanecen pendientes con evidencia.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y regula la traducción conservadora de funciones SAS de texto.

### Modified Capabilities

- Ninguna.

## Impact

Se modifica el reconocedor compartido de expresiones, sus pruebas, el catálogo y `PROGRESS.md`. No se añaden dependencias ni se usa el tenant.
