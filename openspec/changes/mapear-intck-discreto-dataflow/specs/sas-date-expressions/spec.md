# Spec Delta

## Purpose

Define el subconjunto de `INTCK` discreto representable por expresiones calculadas Qlik.

## ADDED Requirements

### Requirement: Mapear fronteras discretas de calendario

El traductor SHALL convertir `INTCK(intervalo, inicio, fin)` con identificadores simples y sin método explícito para `day`, `week`, `month` o `year` a la expresión Qlik equivalente y conservar el estado parcial.

#### Scenario: Intervalos de calendario admitidos
- **WHEN** `INTCK` usa tres argumentos, intervalo literal admitido y campos simples
- **THEN** el traductor cuenta diferencias de días, domingos, meses o años con las expresiones Qlik configuradas.

#### Scenario: Método o intervalo fuera del alcance
- **WHEN** `INTCK` usa método continuo, `qtr`, intervalo modificado o argumento compuesto
- **THEN** el traductor conserva la expresión como `Pending:derive`.

#### Scenario: Datos de fecha sin validar
- **WHEN** se emite una de las expresiones admitidas
- **THEN** las notas indican que tipos, timestamps/fracciones, missing/NULL y ejecución en Qlik real siguen sin validar.
