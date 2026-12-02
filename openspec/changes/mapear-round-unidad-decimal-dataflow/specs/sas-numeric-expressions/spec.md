# Spec Delta

## Purpose

Acotar la traducción de `ROUND` SAS con unidad literal decimal positiva.

## ADDED Requirements

### Requirement: Mapear ROUND con unidad decimal literal positiva

El traductor SHALL convertir `ROUND(campo_simple, unidad_literal_decimal_positiva)` a `Sign([campo]) * Round(Fabs([campo]), unidad)` en un nodo parcial de `Calculate fields`.

#### Scenario: Unidad decimal positiva no potencia de diez
- **WHEN** SAS contiene `ROUND(VALOR, 0.11111)`
- **THEN** el conversor emite `Sign([VALOR]) * Round(Fabs([VALOR]), 0.11111)`.

#### Scenario: Unidad no demostrada
- **WHEN** la unidad es cero, negativa, dinámica, en notación científica o un argumento compuesto
- **THEN** la expresión permanece pendiente.

#### Scenario: Diferencias numéricas pendientes
- **WHEN** la expresión se emite
- **THEN** conserva estado parcial y advierte que fuzzing SAS, precisión binaria Qlik, tipos y missing/NULL no se han validado en DataFlow.
