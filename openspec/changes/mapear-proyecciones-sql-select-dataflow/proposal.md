# Proposal

## Why

El traductor deja algunas proyecciones de `PROC SQL` como `Pending:derive`, aunque DataFlow ya tiene un procesador local para seleccionar y renombrar campos. Un subconjunto explícito y acotado puede ampliar los `.dfw` estructuralmente serializables sin asumir equivalencia para expresiones o entradas ambiguas.

## What Changes

- Convertir proyecciones SQL explícitas de columnas simples sobre una sola entrada `read` a `Select fields`.
- Emitir selección en el orden declarado y pares explícitos para alias simples.
- Mantener pendientes las proyecciones calculadas, ambiguas, repetidas o no demostradas.
- Actualizar la especificación del traductor, las pruebas y la medición del corpus.

## Historias de usuario

### Historia: traducir proyecciones SQL explícitas

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir proyecciones de columnas y alias simples de `PROC SQL`, para obtener un grafo DataFlow serializable cuando el patrón de entrada es inequívoco.

- Criterio: dada una proyección de columnas simples con una sola entrada `read`, el traductor emite `Select fields` con los campos en el orden declarado.
- Criterio: dado un alias simple, el traductor emite su par origen-destino sin alterar los demás nombres.
- Criterio: si una proyección no cumple el subconjunto, el traductor conserva el comportamiento de mapeo que ya tenía para esa forma.
- Criterio: las asignaciones de DATA step y el grafo IR original no cambian.

## Capabilities

### New Capabilities

- `sas-to-qlik-dataflow`: cubre el mapeo conservador de proyecciones SAS a procesadores lógicos DataFlow. Cubre la historia «traducir proyecciones SQL explícitas».

### Modified Capabilities

- Ninguna.

## Impact

- Afecta el mapeador lógico en `src/sgm/qlik_dataflow.py`, sus pruebas unitarias, la especificación OpenSpec y la medición/documentación del corpus.
- Reutiliza el procesador local `Select fields` y su adaptador `.dfw`; no agrega dependencias, llamadas de red, acceso al tenant ni cambios en `src/sgm/backend_talend/`.
- El estado seguirá siendo parcial hasta validarse contra Qlik DataFlow real.
