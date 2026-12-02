# Spec Delta

## Purpose

Describe los candidatos DataFlow para extraer componentes calendario de un serial de fecha SAS simple, manteniendo su estado parcial mientras tipos y valores no estén comprobados en Qlik.

## ADDED Requirements

### Requirement: Traducir componentes calendario de fecha SAS

El traductor SHALL convertir llamadas `YEAR`, `MONTH`, `DAY` y `QTR` de un argumento sobre un identificador simple a expresiones Qlik que ajusten primero el serial SAS y mantengan el candidato parcial con su asignación y evidencia.

#### Scenario: Extraer año, mes o día
- **WHEN** una asignación usa `YEAR`, `MONTH` o `DAY` con un campo simple
- **THEN** el candidato aplica la función Qlik correspondiente sobre el campo con offset SAS/Qlik y conserva estado parcial.

#### Scenario: Extraer trimestre
- **WHEN** una asignación usa `QTR` con un campo simple
- **THEN** el candidato emite `Ceil(Month([campo] + 21916) / 3)` y conserva estado parcial.

#### Scenario: Forma fuera del subconjunto
- **WHEN** una llamada calendario usa argumentos compuestos/anidados, una función no incluida o `WEEKDAY` con argumento compuesto/anidado
- **THEN** la asignación permanece como `Pending:derive`.

#### Scenario: Diferencias semánticas no confirmadas
- **WHEN** se emite cualquiera de estos candidatos
- **THEN** las notas mantienen pendientes tipos, missing/NULL y ejecución real; para `MONTH` también advierten que Qlik devuelve un valor dual y no se prueba equivalencia de su representación textual.
