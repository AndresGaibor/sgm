# Spec Delta

## Purpose

Definir mapeos conservadores de búsqueda SAS a expresiones calculadas Qlik DataFlow.

## ADDED Requirements

### Requirement: FIND con literal ASCII acotado

El traductor SHALL convertir `FIND(campo, literal)` con campo simple y literal ASCII imprimible no vacío a `Index([campo], literal)` como candidato parcial. También SHALL aceptar el modificador `I` aislado o una posición inicial literal entera positiva, pero no ambos a la vez.

#### Scenario: Ignorar mayúsculas

- **WHEN** `FIND` usa el modificador aislado `I`
- **THEN** el candidato compara `Upper([campo])` con la literal ASCII en mayúsculas y conserva la posición 1-based o 0 de ausencia

#### Scenario: Inicio positivo

- **WHEN** `FIND` usa una posición inicial positiva `n` sin modificadores
- **THEN** el candidato busca en `Mid([campo], n)` y devuelve la posición relativa más `n-1`, o 0 si no hay coincidencia

#### Scenario: Forma fuera del subconjunto

- **WHEN** el campo o argumentos son compuestos, la literal está vacía/no ASCII, o se usa `T`, búsqueda inversa o posición no positiva/dinámica
- **THEN** la asignación permanece como `Pending:derive`
