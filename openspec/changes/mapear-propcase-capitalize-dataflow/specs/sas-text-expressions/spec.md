# Spec Delta

## Purpose

Definir la traducción parcial de `PROPCASE` a campos calculados Qlik.

## ADDED Requirements

### Requirement: Mapear PROPCASE de campo simple

El traductor SHALL convertir `PROPCASE(campo_simple)` a `Capitalize([campo])` en un nodo parcial `Calculate fields`, preservando la asignación SAS de origen y la evidencia.

#### Scenario: Campo simple con delimitadores por defecto
- **WHEN** una asignación usa `PROPCASE(text)`
- **THEN** el candidato contiene `Capitalize([text])` y se puede serializar localmente como `.dfw`.

#### Scenario: Delimitador explícito o expresión compuesta
- **WHEN** `PROPCASE` tiene un segundo argumento o un argumento que no es campo simple
- **THEN** permanece `Pending:derive`.

#### Scenario: Semántica no verificada completamente
- **WHEN** se emite el candidato
- **THEN** mantiene estado parcial y notas de validación de límites de palabra, locale, charset y missing/NULL.
