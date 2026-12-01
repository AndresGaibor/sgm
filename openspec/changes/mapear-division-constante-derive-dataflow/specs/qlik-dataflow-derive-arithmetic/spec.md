# Qlik DataFlow derive arithmetic

## ADDED Requirements

### Requirement: División por constante no cero

El traductor SHALL convertir una asignación SAS formada por una sola división binaria cuyos operandos sean campos simples o enteros y cuyo divisor sea un entero literal positivo en una expresión `Calculate fields` de Qlik DataFlow. El nodo resultante MUST mantener estado parcial e incluir la asignación SAS de origen como evidencia.

#### Scenario: Campo dividido por entero literal

- WHEN `ratio=importe/100` aparece como asignación SAS simple
- THEN el traductor emite el campo calculado `ratio` con la expresión `[importe] / 100` y estado parcial.

#### Scenario: División con divisor no demostrable

- WHEN el divisor es cero, un campo o un valor decimal
- THEN el traductor conserva la asignación como `Pending:derive`.
