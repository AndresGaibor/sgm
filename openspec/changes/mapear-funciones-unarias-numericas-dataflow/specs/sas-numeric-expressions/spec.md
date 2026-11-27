# Spec Delta

## Purpose

Define cómo el traductor representa llamadas SAS numéricas unarias explícitas como campos calculados parciales en Qlik DataFlow.

## ADDED Requirements

### Requirement: Map simple unary numeric functions

The translator SHALL map `ABS`, `CEIL`, `FLOOR`, `SQRT`, `LOG`, `EXP`, and `SIGN` calls with one simple field argument to their documented Qlik `Calculate fields` function names and SHALL preserve the source assignment as partial.

#### Scenario: Función unaria admitida
- **WHEN** una asignación SAS contiene una de las siete funciones con exactamente un identificador simple como argumento
- **THEN** el traductor emite un `Calculate fields` con el campo Qlik entre corchetes, la función Qlik correspondiente, evidencia y estado parcial.

### Requirement: Keep other numeric function forms outside the mapping

The translator SHALL preserve its existing behavior for nested calls, compound arguments, other function names, or unsupported arities.

#### Scenario: Argumento compuesto o función distinta
- **WHEN** la llamada contiene una operación dentro del argumento, otra función o una aridad distinta
- **THEN** el traductor no la reclasifica como una de las siete funciones unarias admitidas.

### Requirement: Report unresolved numeric semantics

The translator SHALL keep numeric function candidates partial until types, missing and NULL values, precision, and invalid-domain behavior are validated against Qlik DataFlow.

#### Scenario: Riesgos semánticos no validados
- **WHEN** se emite una expresión candidata mediante `Calculate fields`
- **THEN** su estado continúa parcial y sus notas indican que la equivalencia de tipos, missing/NULL y dominio requiere validación.
