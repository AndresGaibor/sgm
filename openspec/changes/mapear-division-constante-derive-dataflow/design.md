# Design

## Decisiones

1. Reutilizar el conversor binario existente y ampliar el conjunto de operadores solo con `/`.
2. Aceptar división únicamente cuando el operando derecho sea un entero decimal positivo literal. Los demás casos no se aproximan.
3. Conservar el estado parcial porque los tipos, missing/NULL y la ejecución con el conector real no están verificados.
4. No cambiar adaptador, contrato `.dfw` ni backend de Talend.

## Evidencia

- SAS LRCON, `Arithmetic Operators`, pp. 143–144: `/` es división y un missing usado como operando aritmético produce missing; división por cero es operación matemática inválida (p. 144 y pp. 128, 194).
- Qlik Cloud, `Numeric operators`: `/` es división aritmética y los operadores numéricos devuelven un resultado numérico.
- Qlik Cloud, `Calculate fields`: permite expresiones de Qlik Script para crear campos por fila.

## Ingeniería

Se extiende la expresión regular acotada existente, sin parser ni abstracción nueva. Se descartan admitir divisores de campo o decimales porque introducen división entre cero o formato/localización no delimitados por esta entrega. No hay dependencias nuevas. Talend queda fuera del flujo y `src/sgm/backend_talend/` no se modifica. Riesgo residual: compatibilidad de tipos/missing al ejecutar sobre datos reales.

## Pruebas

Una prueba unitaria dirigida traduce divisor literal, conserva divisor cero/variable y valida el estado parcial. La regresión se cubre con la suite y `uv run python tools/ci.py`, que también comprueba corpus y referencias SAS.
