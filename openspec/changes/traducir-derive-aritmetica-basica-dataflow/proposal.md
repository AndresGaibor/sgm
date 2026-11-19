# Proposal

## Why

El traductor ya convierte copias simples de campos, pero deja todas las expresiones aritméticas como pendientes. SAS y Qlik documentan suma, resta y multiplicación con sintaxis equivalente para operandos simples. Se puede ampliar ese subconjunto sin interpretar funciones ni asumir una equivalencia general.

## What Changes

- Traducir una operación binaria `+`, `-` o `*` entre identificadores simples y/o enteros a una expresión de Qlik Script.
- Mantener el estado parcial por falta de esquema de tipos, colisiones y confirmación de la representación de missing SAS en las fuentes Qlik.
- Conservar pendientes división, decimales, paréntesis, exponentes, funciones y otras expresiones.
- Agregar evidencia SAS y Qlik al catálogo y pruebas de frontera.
- No emitir `.dfw` ni conectarse al tenant.

## Acceptance

- `total=valor+1`, `dif=izq-der` y `doble=valor*2` generan expresiones Qlik con referencias `[campo]`.
- Las expresiones fuente SAS se conservan para trazabilidad.
- División, decimal, agrupación, exponente y funciones permanecen pendientes.
- Las asignaciones traducidas siguen parciales mientras los tipos y el tratamiento de missing no estén demostrados.
