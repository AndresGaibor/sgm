# Proposal

## Why

El corpus contiene `ROUND(VALOR, 0.11111)`, una forma decimal positiva que el conversor mantenía pendiente pese a usar la misma semántica de múltiplo que las unidades ya admitidas.

## What Changes

- Ampliar el subconjunto de `ROUND(campo, unidad)` a cualquier unidad literal decimal positiva en notación decimal ordinaria.
- Mantener cero, unidades negativas, notación científica, operandos compuestos y unidades dinámicas como pendientes.
- Conservar el estado parcial por fuzzing SAS, precisión binaria, tipos y missing/NULL no validados en DataFlow.

## Impact

Afecta las expresiones Qlik DataFlow, pruebas, catálogo y `PROGRESS.md`. No añade dependencias ni usa el tenant.
