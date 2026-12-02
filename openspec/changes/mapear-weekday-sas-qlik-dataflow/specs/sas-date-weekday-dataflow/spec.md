# Spec Delta

## Purpose

Definir la conversión conservadora de la numeración semanal SAS a expresiones de Qlik DataFlow para seriales SAS.

## ADDED Requirements

### Requirement: Convertir WEEKDAY de serial SAS

El traductor SHALL convertir `WEEKDAY(campo)` si `campo` es un identificador simple a `WeekDay([campo] + 21916, 6) + 1`, conservando estado parcial y la asignación de origen.

#### Scenario: Campo simple con serial de fecha SAS

- **WHEN** la asignación usa `WEEKDAY` sobre un campo simple con serial de fecha SAS
- **THEN** el campo calculado ajusta la época Qlik, fija domingo y emite la numeración SAS de 1 a 7

#### Scenario: Forma compuesta o anidada

- **WHEN** el argumento de `WEEKDAY` es compuesto o anidado
- **THEN** la asignación permanece como `Pending:derive`

#### Scenario: Tipo/missing sin comprobar

- **WHEN** se emite el candidato para un campo simple
- **THEN** sus notas mantienen el estado parcial y los límites de tipo, missing/NULL y ejecución real
