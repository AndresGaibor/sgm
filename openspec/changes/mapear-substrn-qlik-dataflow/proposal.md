# Proposal

## Why

El corpus contiene tres casos de `SUBSTRN` con campo simple, posición positiva y longitud positiva que siguen como derivaciones pendientes. El procesador `Calculate fields` admite `Mid`, equivalente de extracción candidata para estas formas, siempre que queden explícitas las diferencias aún no verificadas de tipo, charset y missing.

## What Changes

- Traducir `SUBSTRN(campo, posición, longitud)` solo con un campo simple y enteros literales positivos a `Mid`.
- Conservar asignación fuente y estado parcial con notas sobre caracteres multibyte, campos numéricos y missing/NULL.
- Mantener pendientes los argumentos compuestos, índices no positivos, longitud omitida/dinámica y demás variantes.
- Medir los 388 casos antes/después.

## Historias de usuario

### Historia: extraer un segmento de campo con SUBSTRN

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir `SUBSTRN` con campo y límites positivos explícitos, para producir un candidato `Calculate fields` basado en `Mid` sin perder los límites semánticos.

- Criterio: un campo simple y dos enteros positivos explícitos producen `Mid([campo], posición, longitud)`, con asignación fuente, evidencia y estado parcial.
- Criterio: posición o longitud no positiva/dinámica, longitud omitida y argumentos compuestos permanecen pendientes.
- Criterio: notas mantienen la conversión de campos numéricos, SBCS/multibyte y missing/NULL sin declarar equivalencia completa.

## Capabilities

### New Capabilities

- `sas-string-extraction`: cubre candidatos de extracción de subcadenas en expresiones Qlik DataFlow.

### Modified Capabilities

- Ninguna.

## Impact

- Afecta el reconocedor Qlik, pruebas unitarias, catálogo de equivalencias y `PROGRESS.md`.
- Reutiliza `Mid` y el serializador actuales; no agrega dependencias, no conecta al tenant ni altera Talend.
