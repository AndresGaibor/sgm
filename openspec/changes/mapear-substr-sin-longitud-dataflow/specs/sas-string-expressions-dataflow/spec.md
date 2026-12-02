# Spec Delta

## Purpose

Definir la traducción conservadora de `SUBSTR` SAS a expresiones de campos calculados de Qlik DataFlow.

## ADDED Requirements

### Requirement: SUBSTR sin longitud

El traductor SHALL convertir `SUBSTR(campo, posición)` cuando `campo` sea un identificador simple y `posición` un entero literal positivo a `Mid([campo], posición)` como campo calculado parcial.

#### Scenario: Longitud omitida

- **WHEN** una asignación usa `SUBSTR(campo, posición)` con campo simple y posición positiva
- **THEN** el campo calculado usa `Mid([campo], posición)` y conserva la asignación fuente y sus límites semánticos

#### Scenario: Forma fuera del subconjunto

- **WHEN** la posición no es positiva/literal, el campo es compuesto, o se usa `SUBSTRN` sin longitud
- **THEN** la asignación permanece como `Pending:derive`
