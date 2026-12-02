# Spec Delta

## Purpose

Define la traducción de la función SAS `LEFT` sobre un campo simple, preservando los blancos desplazados al final y explicitando que el resultado depende del texto cargado por el conector.

## ADDED Requirements

### Requirement: Mapear LEFT de un campo simple conservando blancos

El traductor SHALL convertir `LEFT(campo_simple)` en un campo calculado Qlik que retire los blancos iniciales, los agregue al final y conserve el largo de la cadena de entrada.

#### Scenario: Alinear un campo de texto simple
- **WHEN** una asignación SAS usa `LEFT` con un único identificador de campo
- **THEN** el traductor emite `Calculate fields` con una expresión que reubica los blancos iniciales al final y conserva el orden de caracteres

#### Scenario: Argumento compuesto
- **WHEN** `LEFT` recibe una expresión compuesta o anidada
- **THEN** el traductor conserva `Pending:derive`

#### Scenario: Dependencia del esquema y conector
- **WHEN** se mapea `LEFT` con un campo simple sin validar el conector de entrada en Qlik
- **THEN** el nodo permanece parcial y declara que tipo, preservación de espacios y ejecución real requieren validación
