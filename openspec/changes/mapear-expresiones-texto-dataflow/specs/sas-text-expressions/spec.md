# Spec Delta

## Purpose

Acotar la traducción de funciones de longitud y pertenencia de texto SAS a expresiones de campos calculados Qlik.

## ADDED Requirements

### Requirement: Mapear LENGTH y LENGTHN de un campo simple

El traductor SHALL convertir `LENGTH(campo_simple)` y `LENGTHN(campo_simple)` a expresiones Qlik que recortan blancos finales y conservan el resultado SAS para cadenas en blanco/NULL, en un nodo parcial `Calculate fields`.

#### Scenario: Longitud de campo con blanco SAS
- **WHEN** se usa `LENGTH(text)` o `LENGTHN(text)`
- **THEN** se emite `If(IsNull([text]) or Len(RTrim([text])) = 0, 1, Len(RTrim([text])))` para `LENGTH`, o `If(IsNull([text]), 0, Len(RTrim([text])))` para `LENGTHN`.

#### Scenario: Otras longitudes
- **WHEN** se usa `LENGTHC`, un argumento compuesto o más de un argumento
- **THEN** permanece `Pending:derive`.

### Requirement: Mapear pertenencia de texto en asignación condicional

El traductor SHALL convertir condiciones `campo IN (literales)` y `campo NOT IN (literales)` con un campo simple y 1–5 literales ASCII seguros a `Match(RTrim([campo]), literales)` de forma parcial y sensible a mayúsculas.

#### Scenario: Pertenencia de texto
- **WHEN** la condición usa `IN` con literales de texto ASCII no vacíos
- **THEN** genera la condición `If(IsNull([campo]), 0, Match(RTrim([campo]), valores) > 0)`.

#### Scenario: No pertenencia incluyendo missing
- **WHEN** la condición usa `NOT IN` con literales de texto ASCII no vacíos
- **THEN** genera `If(IsNull([campo]), 1, Match(RTrim([campo]), valores) = 0)`.

#### Scenario: Formas fuera del alcance
- **WHEN** la lista es numérica, vacía, excede cinco valores, contiene literales inseguros o la condición usa expresiones compuestas/subconsultas
- **THEN** permanece `Pending:derive`.

#### Scenario: Equivalencia parcial
- **WHEN** cualquiera de los candidatos se emite
- **THEN** conserva evidencia y notas sobre tipos, bytes/charset, missing/NULL y ejecución Qlik pendientes.
