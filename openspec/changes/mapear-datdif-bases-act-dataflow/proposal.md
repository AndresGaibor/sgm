# Proposal

## Why

Tres casos del corpus dejan pendientes llamadas a `DATDIF` con bases `ACT/ACT`, `ACT/360` y `ACT/365`. SAS documenta que estas bases cuentan días calendario reales; la resta de seriales de fecha Qlik produce la misma diferencia diaria.

## What Changes

- Mapear `DATDIF(campo_inicio, campo_fin, base_ACT_explícita)` a `[campo_fin] - [campo_inicio]`.
- Limitar las bases a `ACT/ACT`, `ACT/360` y `ACT/365`, con campos simples.
- Mantener `30/360`, base dinámica y expresiones compuestas como `Pending:derive`.
- Mantener el estado parcial porque el tipo de fecha, missing/NULL y ejecución real aún requieren validación.
- Medir el efecto diferencial en los 388 casos del corpus.

## Historia de usuario

Como usuario del traductor SAS→Qlik DataFlow, quiero convertir estas bases de `DATDIF` a una resta de campos calculados, preservando el orden inicio/fin y dejando pendientes las bases con otra semántica.

## Capabilities

### New Capabilities

- `sas-date-expressions`: amplía el subconjunto documentado de funciones de fecha.

### Modified Capabilities

- Ninguna.

## Impact

Afecta el reconocedor de expresiones DataFlow, sus pruebas, el catálogo y `PROGRESS.md`. No añade dependencias ni usa el tenant.
