# Spec Delta

## Purpose

Define el mapeo conservador de `DATDIF` para bases que cuentan días calendario reales.

## ADDED Requirements

### Requirement: Mapear DATDIF con base ACT explícita

El traductor SHALL convertir `DATDIF(inicio, fin, base)` a `[fin] - [inicio]` como `Calculate fields` parcial cuando inicio/fin sean identificadores simples y la base literal sea `ACT/ACT`, `ACT/360` o `ACT/365`.

#### Scenario: Base ACT conocida
- **WHEN** una asignación usa campos simples y una de las tres bases ACT admitidas
- **THEN** el traductor emite `[fin] - [inicio]`, conserva evidencia y marca el nodo parcial.

#### Scenario: Base no admitida o expresión compuesta
- **WHEN** `DATDIF` usa `30/360`, una base dinámica, argumentos compuestos o una forma fuera del subconjunto
- **THEN** el traductor conserva la asignación como `Pending:derive`.

#### Scenario: Límites no validados
- **WHEN** se emite el candidato
- **THEN** las notas indican que representación/tipo de fechas, missing/NULL y ejecución real requieren validación.
