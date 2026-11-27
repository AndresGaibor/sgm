# Spec Delta

## Purpose

Define candidatos de traducción de formatos numéricos SAS a expresiones calculadas Qlik, con límites visibles sobre la representación textual y numérica resultante.

## ADDED Requirements

### Requirement: Traducir PUT con formato Z2

El traductor SHALL convertir `PUT` de un identificador simple con formato `Z2.` a `Num([campo], '00')` y SHALL conservar la asignación, evidencia y estado parcial.

#### Scenario: Campo simple con Z2
- **WHEN** una asignación usa `PUT(campo, Z2.)` sin composición adicional
- **THEN** el traductor emite `Num([campo], '00')` como `Calculate fields` parcial.

#### Scenario: Otro formato o argumento
- **WHEN** `PUT` usa otro ancho/formato o una expresión de campo compuesta
- **THEN** la asignación permanece como `Pending:derive`.

#### Scenario: Representación todavía no validada
- **WHEN** el traductor emite el candidato `Z2.`
- **THEN** las notas mantienen pendientes dual, negativos, overflow, missing/NULL y ejecución Qlik real.
