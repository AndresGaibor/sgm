# Proposal

## Why

El corpus contiene asignaciones `REPEAT` simples que el traductor deja pendientes. SAS define que `REPEAT(texto,n)` devuelve `n+1` copias, mientras Qlik ofrece `Repeat(texto,count)` con un contador de copias; un subconjunto literal y no negativo puede representarse con el ajuste explícito.

## What Changes

- Traducir `REPEAT(campo_simple, entero_literal_no_negativo)` a `Repeat([campo], n + 1)` dentro de `Calculate fields`.
- Mantener pendientes los argumentos compuestos, cadenas/literales, contadores negativos, fraccionarios y dinámicos.
- Registrar equivalencia parcial y sus límites de missing/NULL, longitud y ejecución real.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero mapear llamadas `REPEAT` con campo simple y contador literal no negativo, para reducir expresiones pendientes sin alterar el número de copias.

Criterios de aceptación:

- `REPEAT(campo,0)` se emite como `Repeat([campo], 1)` y `REPEAT(campo,2)` como `Repeat([campo], 3)`.
- Formas no incluidas en ese patrón siguen pendientes y conservan su evidencia SAS.
- Los nodos emitidos permanecen parciales hasta validar longitud, missing/NULL y ejecución en Qlik.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y define la traducción conservadora de funciones SAS de texto a expresiones de campos calculados Qlik.

### Modified Capabilities

- Ninguna.

## Impact

Se modifica el traductor de expresiones en `src/sgm/qlik_dataflow_basic.py`, sus pruebas en `tests/unit/test_qlik_dataflow.py`, el catálogo de equivalencias y `PROGRESS.md`. No se agregan dependencias ni se conecta el tenant.
