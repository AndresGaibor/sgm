# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones calculadas Qlik DataFlow, manteniendo pendientes las formas cuya equivalencia no esté demostrada.

## ADDED Requirements

### Requirement: Traducción escalar de TRIM
El traductor SHALL convertir `TRIM(campo)` cuando `campo` sea un identificador simple a una expresión Qlik que quite blancos finales, conserve los iniciales y marque el resultado parcial.

#### Scenario: Campo simple
- **WHEN** una asignación usa `TRIM(campo)` sobre un campo simple
- **THEN** el DataFlow contiene `RTrim([campo])` en un campo calculado parcial con evidencia SAS

#### Scenario: Concatenación o argumento compuesto
- **WHEN** `TRIM` aparece dentro de una concatenación o recibe un argumento compuesto
- **THEN** la expresión permanece como `Pending:derive`
