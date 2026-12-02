# Spec Delta

## Purpose

Permite traducir formas SAS acotadas a Qlik DataFlow manteniendo las expresiones no demostradas como pendientes.

## ADDED Requirements

### Requirement: Traducir INT numérico simple
El traductor SHALL convertir `INT(campo_simple)` a una expresión Qlik de truncamiento hacia cero con la tolerancia numérica SAS documentada y estado parcial.

#### Scenario: Campo positivo o negativo
- **WHEN** una asignación aplica `INT` a un identificador simple
- **THEN** el campo calculado produce el entero hacia cero para positivos y negativos, y conserva la regla SAS para valores a 1E-12 de un entero

#### Scenario: Argumento compuesto
- **WHEN** `INT` recibe una expresión compuesta o anidada
- **THEN** la asignación queda como `Pending:derive`

### Requirement: Traducir TRANSLATE con listas simples no solapadas
El traductor SHALL convertir `TRANSLATE` sobre un campo simple cuando los caracteres `to` y `from` sean listas ASCII alfabéticas, iguales en longitud, sin duplicados en `from` y sin solapamiento entre ambas.

#### Scenario: Reemplazo carácter por carácter
- **WHEN** una asignación usa `TRANSLATE(campo, to, from)` dentro del subconjunto permitido
- **THEN** el campo calculado sustituye cada carácter de `from` por el carácter correspondiente de `to` y conserva los demás

#### Scenario: Listas con solapamiento o longitud distinta
- **WHEN** las listas se solapan, tienen longitudes distintas, son vacías o contienen caracteres fuera del subconjunto
- **THEN** la asignación queda como `Pending:derive`

#### Scenario: Fuente o argumentos compuestos
- **WHEN** el origen, `to` o `from` son expresiones compuestas o hay argumentos adicionales
- **THEN** la asignación queda como `Pending:derive`
