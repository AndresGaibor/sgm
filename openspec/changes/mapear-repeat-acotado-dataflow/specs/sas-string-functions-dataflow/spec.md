# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones calculadas Qlik DataFlow, conservando pendientes las formas cuya equivalencia no esté demostrada.

## ADDED Requirements

### Requirement: Traducción acotada de REPEAT
El traductor SHALL convertir `REPEAT(campo,n)` solo cuando el campo sea un identificador simple y `n` sea un literal entero no negativo, emitiendo una expresión Qlik que repita el campo `n+1` veces y marcando el resultado como parcial.

#### Scenario: Contador literal cero
- **WHEN** una asignación usa `REPEAT(campo,0)`
- **THEN** el DataFlow contiene `Repeat([campo], 1)` como campo calculado parcial

#### Scenario: Contador literal positivo
- **WHEN** una asignación usa `REPEAT(campo,2)`
- **THEN** el DataFlow contiene `Repeat([campo], 3)` como campo calculado parcial

#### Scenario: Forma fuera del subconjunto
- **WHEN** el campo o el contador no cumplen el patrón simple y literal no negativo
- **THEN** el traductor conserva la expresión como `Pending:derive` con evidencia de origen
