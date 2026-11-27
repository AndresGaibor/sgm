# Spec Delta

## Purpose

Define candidatos Qlik para extracción de subcadenas SAS cuando el campo, la posición y la longitud están escritos de forma simple y explícita, sin ocultar límites de representación.

## ADDED Requirements

### Requirement: Traducir SUBSTRN con límites positivos explícitos

El traductor SHALL convertir `SUBSTRN` sobre un identificador simple con posición y longitud enteras positivas a un candidato `Mid` y SHALL conservar la asignación de origen, evidencia y estado parcial.

#### Scenario: Campo y límites simples
- **WHEN** una asignación contiene `SUBSTRN(campo, posición, longitud)` con enteros positivos
- **THEN** se emite `Mid([campo], posición, longitud)` como `Calculate fields` parcial.

#### Scenario: Argumentos fuera del subconjunto
- **WHEN** falta la longitud, un límite no es un entero positivo literal o un argumento contiene una expresión
- **THEN** la asignación permanece como `Pending:derive`.

#### Scenario: Diferencias de representación pendientes
- **WHEN** se emite un candidato `SUBSTRN`
- **THEN** las notas dejan sin validar campos numéricos, SBCS/multibyte y missing/NULL, y no declaran equivalencia semántica completa.
