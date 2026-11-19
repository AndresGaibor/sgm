# Spec Delta

## ADDED Requirements

### Requirement: Traducir aritmética binaria básica a Calculate fields

El adaptador SHALL traducir a `Calculate fields` una asignación `derive` con exactamente una operación binaria `+`, `-` o `*` y operandos que sean identificadores simples o enteros sin signo. SHALL convertir referencias de campo a sintaxis Qlik entre corchetes, conservar la asignación SAS y mantener el estado `parcial` mientras falten el esquema de tipos y la semántica de missing/null de la entrada.

#### Scenario: Suma de un campo y un entero

- **WHEN** se compila `total=valor+1`
- **THEN** el componente contiene la expresión `[valor] + 1`, conserva `total=valor+1` como origen y queda parcial.

#### Scenario: Resta y multiplicación entre operandos simples

- **WHEN** se compila una resta entre dos nombres de campo o una multiplicación campo-entero
- **THEN** el componente convierte cada campo a `[campo]`, conserva el operador, el orden y el estado parcial.

### Requirement: Mantener pendiente la aritmética fuera del subconjunto verificado

El adaptador SHALL conservar como `Pending:derive` expresiones con división, decimales, paréntesis, exponentes, operadores unarios, funciones o más de una operación binaria.

#### Scenario: División y expresiones no lineales

- **WHEN** la asignación contiene división, decimal, paréntesis o exponente
- **THEN** permanece pendiente con su expresión SAS original y no se presenta como expresión Qlik traducida.
