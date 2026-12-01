# Spec Delta

## Purpose

Define la traducción de `YRDIF` con base ACT de denominador fijo.

## ADDED Requirements

### Requirement: Mapear YRDIF ACT/360 y ACT/365

El traductor SHALL convertir `YRDIF(inicio, fin, base)` con campos simples y base literal `ACT/360` o `ACT/365` a la diferencia de fechas dividida por el denominador de la base, conservando evidencia y estado parcial.

#### Scenario: Base de denominador fijo
- **WHEN** la asignación usa `ACT/360` o `ACT/365` explícito y dos identificadores simples
- **THEN** emite `([fin] - [inicio]) / 360` o `/ 365` en `Calculate fields`.

#### Scenario: Bases restantes
- **WHEN** `YRDIF` usa `ACT/ACT`, `30/360`, `AGE`, base omitida/dinámica o argumentos compuestos
- **THEN** permanece `Pending:derive`.

#### Scenario: Límites semánticos pendientes
- **WHEN** se emite un candidato
- **THEN** las notas conservan la necesidad de validar tipo/representación de fecha, missing/NULL y ejecución Qlik.
