# Spec Delta

## Purpose

Define el subconjunto de expresiones de fecha SAS que el traductor puede representar como expresiones candidatas de campos calculados Qlik, conservando límites explícitos de equivalencia.

## ADDED Requirements

### Requirement: Traducir MDY con año literal de cuatro cifras

El traductor SHALL convertir `MDY` con mes y día como identificadores simples y año literal de cuatro cifras entre 1000 y 9999 a una expresión Qlik de fecha ajustada al serial SAS, conservando la asignación original, evidencia y estado parcial.

#### Scenario: Mes y día son campos simples
- **WHEN** una asignación usa `MDY(mes, día, año)` con dos identificadores y un año literal entre 1000 y 9999
- **THEN** el traductor emite `MakeDate(año, [mes], [día]) - 21916` en `Calculate fields` y mantiene el nodo parcial.

#### Scenario: La expresión no pertenece al subconjunto
- **WHEN** `MDY` usa año dinámico, literal fuera del rango admitido, mes/día compuestos u otra forma no simple
- **THEN** el traductor conserva la asignación como `Pending:derive`.

#### Scenario: Los límites semánticos siguen pendientes
- **WHEN** el traductor emite el candidato `MDY`
- **THEN** las notas identifican que tipos, missing/NULL, entradas inválidas y ejecución en Qlik requieren validación y no se declaran equivalentes.
