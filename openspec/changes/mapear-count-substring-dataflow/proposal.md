# Proposal

## Why

El corpus tiene dos asignaciones pendientes de `COUNT` de subcadena: una sensible a mayúsculas y otra con modificador `I`. SAS y Qlik cuentan coincidencias con funciones documentadas; Qlik además ofrece `Upper` para buscar sin distinguir caso.

## What Changes

- Traducir `COUNT(campo_simple, literal_ASCII_no_vacío)` a `SubStringCount`.
- Traducir la misma forma con modificador aislado `I` aplicando `Upper` a campo y literal ASCII.
- Mantener pendientes listas vacías/no ASCII, modificadores distintos o combinados, argumentos compuestos y funciones anidadas.
- Registrar el estado parcial por solapamiento indefinido en SAS, charset, missing/NULL y ejecución real.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero migrar conteos simples de subcadenas con sensibilidad de caso explícita, para cubrir usos frecuentes de `COUNT` con funciones disponibles en campos calculados.

Criterios de aceptación:

- `COUNT(campo, 'an')` se convierte a `SubStringCount([campo], 'an')` como candidato parcial.
- `COUNT(campo, 'a', 'i')` se convierte a `SubStringCount(Upper([campo]), 'A')` como candidato parcial.
- Formas fuera del subconjunto permanecen `Pending:derive` con evidencia de origen.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y amplía traducciones conservadoras de funciones de texto.

### Modified Capabilities

- Ninguna.

## Impact

Se modifican el reconocedor de expresiones DataFlow, pruebas, catálogo y `PROGRESS.md`. No se añaden dependencias ni se usa el tenant.
