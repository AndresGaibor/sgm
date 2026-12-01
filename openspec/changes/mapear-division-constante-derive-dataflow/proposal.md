# Proposal

## Historias de usuario

### Como persona que migra SAS a Qlik DataFlow, quiero traducir divisiones con un divisor entero literal no cero, para convertir cálculos frecuentes sin arriesgar divisiones entre cero.

- `importe / 100` se convierte en una expresión de campo calculado Qlik.
- Un divisor `0`, variable, decimal o una expresión compuesta permanece pendiente.
- La asignación traducida mantiene estado parcial y evidencia de la expresión SAS.

## Why

El mapeo aritmético existente acepta suma, resta y multiplicación, pero deja toda división pendiente. SAS y Qlik documentan `/` como operador de división. Limitar el divisor a un entero literal positivo evita el caso SAS documentado como operación matemática inválida por división entre cero y no requiere inferir datos.

## What Changes

- Ampliar la conversión de una operación binaria simple para aceptar `/` solo con divisor entero literal positivo.
- Mantener pendientes divisor cero, variable, operandos decimales, paréntesis y expresiones compuestas.
- Actualizar la evidencia y límites del catálogo y `PROGRESS.md`.
- No emitir un archivo importable ni conectarse al tenant; no cambia la frontera con `src/sgm/backend_talend/`.

## Acceptance

- `ratio=importe/100` genera `[importe] / 100` en `Calculate fields`.
- `ratio=8/2` genera `8 / 2`.
- Divisor cero o variable, decimales y expresiones compuestas siguen como `Pending:derive`.
- El resultado sigue parcial por tipos y representación de missing/NULL sin verificar.

## Capacidades

- `qlik-dataflow-derive-arithmetic`: historia de traducción de división acotada.
