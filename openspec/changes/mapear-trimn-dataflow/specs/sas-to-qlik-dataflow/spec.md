# Spec Delta

## Purpose

Define el mapeo conservador de `TRIMN` sobre un campo simple a un campo calculado DataFlow, manteniendo visibles las diferencias no verificadas de missing, longitud y conector.

## ADDED Requirements

### Requirement: Mapear TRIMN de un campo simple

El traductor SHALL convertir `TRIMN(campo_simple)` a un campo calculado Qlik que elimine los blancos finales, con estado parcial hasta validar missing/NULL y el conector.

#### Scenario: Campo simple
- **WHEN** una asignación SAS aplica `TRIMN` a un identificador simple
- **THEN** el traductor emite `Calculate fields` con `RTrim([campo])` y estado parcial

#### Scenario: Argumento compuesto
- **WHEN** `TRIMN` recibe una expresión compuesta o anidada
- **THEN** el traductor mantiene `Pending:derive`

#### Scenario: Entrada totalmente en blanco o missing
- **WHEN** el campo de entrada puede representar missing como espacios, cadena vacía o NULL según el conector
- **THEN** el nodo parcial informa que el resultado de longitud cero y su representación deben validarse en Qlik real
