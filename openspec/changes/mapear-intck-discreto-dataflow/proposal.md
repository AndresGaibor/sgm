# Proposal

## Why

Cuatro casos del corpus usan `INTCK` con método discreto por omisión e intervalos `day`, `week`, `month` y `year`. El adaptador todavía no representa estos conteos de fronteras de calendario.

## What Changes

- Mapear esas cuatro formas con campos simples a expresiones `Calculate fields`.
- Fijar domingo para el intervalo SAS `week` y convertir seriales SAS antes de usar fechas Qlik.
- Mantener parcial por datos de fecha/timestamp, missing/NULL y ausencia de ejecución real.
- Mantener pendientes método continuo, trimestre, intervalos modificados y argumentos compuestos.
- Medir el efecto diferencial sobre los 388 casos.

## Historia de usuario

Como usuario del traductor SAS→Qlik DataFlow, quiero traducir los conteos de fronteras de calendario del método discreto por omisión para conservar el resultado de las formas frecuentes de `INTCK`.

## Capabilities

### New Capabilities

- `sas-date-expressions`: amplía el subconjunto de expresiones de calendario.

### Modified Capabilities

- Ninguna.

## Impact

Afecta el reconocedor DataFlow, pruebas, catálogo y `PROGRESS.md`. No añade dependencias ni usa el tenant.
