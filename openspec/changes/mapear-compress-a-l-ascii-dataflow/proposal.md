# Proposal

## Why

El corpus mantiene dos vectores de `COMPRESS` pendientes que usan los modificadores aislados `A` y `L` con lista vacía. SAS documenta ambos como clases de letras; en el subconjunto ASCII, `PurgeChar` puede expresar esa eliminación usando listas literales explícitas.

## What Changes

- Traducir `COMPRESS(campo, '', 'a')` y `COMPRESS(campo, '', 'l')` con campo simple a expresiones `PurgeChar` sobre alfabetos ASCII explícitos.
- Dejar pendientes listas no vacías, combinaciones de modificadores, argumentos compuestos y charset no demostrado; conservar estado parcial y evidencia SAS.
- Medir el cambio contra los mismos 388 casos y actualizar catálogo y `PROGRESS.md`.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero que las formas simples de `COMPRESS` con `A` y `L` se representen mediante `PurgeChar`, para ampliar la cobertura de funciones de texto sin ocultar las limitaciones de charset.

Criterios de aceptación:

- `COMPRESS(campo, '', 'a')` emite `PurgeChar([campo], 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')` como candidato parcial.
- `COMPRESS(campo, '', 'l')` emite `PurgeChar([campo], 'abcdefghijklmnopqrstuvwxyz')` como candidato parcial.
- Modificadores combinados, listas no vacías y argumentos compuestos permanecen `Pending:derive` con evidencia.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y amplía las formas conservadoras de funciones SAS de texto.

### Modified Capabilities

- Ninguna.

## Impact

Se modifican el reconocedor de expresiones DataFlow, sus pruebas, el catálogo de equivalencias y `PROGRESS.md`. No se añaden dependencias ni se usa el tenant.
