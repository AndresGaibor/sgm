# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones de campos calculados Qlik DataFlow, conservando evidencia y pendientes cuando el charset o la semántica no están demostrados.

## ADDED Requirements

### Requirement: COUNT de subcadena con literal ASCII
El traductor SHALL convertir `COUNT(campo, literal_ASCII_no_vacío)` a una expresión calculada Qlik parcial que cuente ocurrencias sensibles a mayúsculas.

#### Scenario: Conteo sensible a mayúsculas
- **WHEN** una asignación usa `COUNT(campo, 'an')`
- **THEN** el campo calculado contiene `SubStringCount([campo], 'an')`

### Requirement: COUNT de subcadena que ignora mayúsculas
El traductor SHALL convertir `COUNT(campo, literal_ASCII_no_vacío, 'i')` a una expresión calculada parcial que normaliza a mayúsculas el campo y el literal.

#### Scenario: Conteo sin distinguir caso
- **WHEN** una asignación usa `COUNT(campo, 'a', 'i')`
- **THEN** el campo calculado contiene `SubStringCount(Upper([campo]), 'A')`

### Requirement: COUNT fuera del subconjunto
El traductor SHALL dejar formas de `COUNT` con modificadores distintos/combinados, literales vacíos/no ASCII o argumentos compuestos como `Pending:derive` con evidencia.

#### Scenario: Forma no admitida
- **WHEN** una asignación usa un modificador `T`, una lista vacía o un argumento compuesto
- **THEN** la asignación permanece `Pending:derive` con evidencia de origen
