# Proposal

## Why

El catálogo identifica `Calculate fields` como candidato para asignaciones SAS, pero el traductor todavía conserva todo `derive` como pendiente. Un caso acotado y demostrable es copiar una variable a un nombre distinto. Debe poder representarse sin tratar expresiones SAS generales como expresiones Qlik.

## What Changes

- Mapear `derive` con expresiones que sean solo un identificador SAS simple a `Calculate fields` con referencia Qlik entre corchetes.
- Emitir un procesador por asignación para conservar el orden y las dependencias secuenciales de DATA step.
- Dejar como pendientes expresiones aritméticas, autoasignaciones, atributos declarados, estado u otras formas no verificadas.
- Actualizar las pruebas y el catálogo con los límites y la evidencia.
- No generar `.dfw`, conectar con el tenant ni traducir expresiones SAS generales.

## Acceptance

- Una asignación `primero=valor; segundo=primero;` produce dos procesadores ordenados y conectados.
- El parámetro lógico conserva la asignación SAS y representa la expresión Qlik como `[valor]` / `[primero]`.
- Aritmética y autoasignación permanecen pendientes con su motivo, sin copiar texto SAS al campo de expresión Qlik.
- Los pasos `derive` dentro de un `map.steps` lineal conservan su posición respecto a `rename` y `select`.
