# Proposal

## Why

El corpus conserva `WEEKDAY(FECHA_SAS)` como `Pending:derive` aunque la entrada del caso es un serial SAS numérico conocido. SAS numera domingo–sábado como 1–7; Qlik ofrece `WeekDay(date, first_week_day)` con valor numérico 0–6 configurable.

## What Changes

- Traducir solo `WEEKDAY(campo_simple)` a `WeekDay([campo] + 21916, 6) + 1` como candidato parcial.
- Mantener visibles los requisitos de serial de fecha SAS y los límites de tipo y missing/NULL.
- Dejar formas compuestas o anidadas pendientes.

## Impact

Se ajustan la expresión de fechas, pruebas, catálogo, diseño de la cobertura previa de componentes calendario y `PROGRESS.md`. No cambia el formato `.dfw`, el backend Talend, la conexión al tenant ni las dependencias.
