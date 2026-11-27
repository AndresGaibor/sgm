# Proposal

## Why

El corpus contiene expresiones unarias numéricas frecuentes que el traductor conserva como pendientes, aunque SAS y Qlik documentan funciones correspondientes y el procesador `Calculate fields` admite esas expresiones. Un subconjunto de llamadas sobre un campo simple permitirá generar candidatos DataFlow sin afirmar equivalencia para dominios inválidos, missing ni NULL.

## What Changes

- Mapear llamadas de un solo argumento campo simple: `ABS`, `CEIL`, `FLOOR`, `SQRT`, `LOG`, `EXP` y `SIGN`.
- Mantener las formas como parciales, con su asignación original y evidencia.
- Mantener pendientes las llamadas anidadas, argumentos compuestos, funciones no incluidas y otras aridades.
- Medir el cambio diferencial en el corpus de 388 casos.

## Historias de usuario

### Historia: traducir funciones unarias numéricas simples

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir funciones numéricas unarias sobre un campo explícito, para obtener un `Calculate fields` candidato sin perder la referencia a la asignación SAS.

- Criterio: para las siete funciones enumeradas y un identificador simple, el traductor emite la función Qlik documentada con el campo entre corchetes y conserva la asignación fuente.
- Criterio: el candidato tiene estado parcial y evidencia del origen.
- Criterio: no se convierten argumentos compuestos, anidados ni funciones no enumeradas.
- Criterio: missing/NULL, dominio, precisión y tipos no se marcan como equivalentes demostrados.

## Capabilities

### New Capabilities

- `sas-numeric-expressions`: cubre el subconjunto de funciones numéricas unarias SAS representable por expresiones de `Calculate fields`. Cubre la historia «traducir funciones unarias numéricas simples».

### Modified Capabilities

- Ninguna.

## Impact

- Afecta `src/sgm/qlik_dataflow_basic.py`, pruebas del mapeador, el catálogo Qlik y `PROGRESS.md`.
- Reutiliza el nodo y serializador existentes, no agrega dependencias, no accede al tenant y no modifica `src/sgm/backend_talend/`.
