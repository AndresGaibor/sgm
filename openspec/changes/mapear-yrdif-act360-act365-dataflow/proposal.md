# Proposal

## Why

Dos casos del corpus usan `YRDIF` con `ACT/360` y `ACT/365` y tienen esperado independiente. SAS define ambas bases como días calendario reales divididos por un denominador fijo; la IR aún los mantiene pendientes.

## What Changes

- Mapear únicamente `YRDIF(inicio, fin, 'ACT/360'|'ACT/365')` con campos simples.
- Emitir diferencia de seriales de fecha dividida entre 360 o 365.
- Mantener parciales por tipos, valores faltantes y ejecución Qlik no validada.
- Dejar pendientes `ACT/ACT`, `30/360`, `AGE`, base omitida/dinámica y argumentos compuestos.
- Medir el resultado en los 388 casos del corpus.

## Historia de usuario

Como usuario del traductor SAS→Qlik DataFlow, quiero convertir las bases YRDIF con denominador fijo a campos calculados sin inventar la lógica de aniversario de las otras bases.

## Capabilities

### New Capabilities

- `sas-date-expressions`: amplía el mapeo de funciones SAS de fecha.

### Modified Capabilities

- Ninguna.

## Impact

Afecta el reconocedor de expresiones DataFlow, pruebas, catálogo y `PROGRESS.md`. No añade dependencias ni usa el tenant.
