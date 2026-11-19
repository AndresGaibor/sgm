# Proposal

## Why

La IR distingue los `JOIN` de PROC SQL (`keys` explícitas) de DATA step `MERGE` (`by`, `in_flags`, `modo`). Qlik DataFlow documenta un procesador `Join` de dos entradas y tipos inner/left/right/full. Se puede mapear el subconjunto SQL de igualdad sin confundirlo con la semántica fila a fila de `MERGE`.

## What Changes

- Convertir joins con exactamente dos entradas, llaves explícitas de igualdad y tipo inner/left/right/full a nodos lógicos `Join`.
- Preservar el orden de entradas y los parámetros/evidencia SAS.
- Omitir el `derive` vacío de salida que la compilación produce para `SELECT *`, porque no transforma campos.
- Mantener el estado parcial por diferencias no verificadas en missing/NULL y nombres/collisiones de columnas.
- Conservar `MERGE`, cross join, condiciones arbitrarias y formas incompletas como pendientes.
- No generar `.dfw` ni conectar al tenant.

## Acceptance

- SQL joins inner/left/right/full de dos entradas generan un `Join` con condiciones simples y aristas de entrada ordenadas.
- El `SELECT *` compilado no añade un `Pending:derive` vacío tras el Join.
- `MERGE`, cross join, condiciones no reducidas a llaves y joins sin dos entradas permanecen pendientes.
