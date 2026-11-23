# Spec Delta

## ADDED Requirements

### Requirement: Mapear ordenamientos con claves simples explícitas

El adaptador SHALL representar un `sort` con exactamente una entrada, una o más claves de campo simples y una dirección válida por clave como `Sort` parcial. SHALL conservar orden de claves, direcciones, parámetros SAS originales y evidencia; SHALL dejar pendiente la equivalencia de colación, valores missing y orden estable de filas empatadas.

#### Scenario: PROC SORT con direcciones mixtas

- **WHEN** PROC SORT declara claves simples con `DESCENDING` aplicado a algunas de ellas
- **THEN** se genera `Sort` parcial con un campo Qlik por clave, dirección ascendente o descendente y la fuente SAS conservada.

#### Scenario: ORDER BY con dirección por clave

- **WHEN** SQL ORDER BY declara una o más claves simples y sus direcciones
- **THEN** se conserva su orden y se usa ascendente cuando la IR no indica `descending`.

### Requirement: Mantener pendiente el sort fuera del subconjunto explícito

El adaptador SHALL dejar `Pending:sort` si no demuestra una sola entrada, si la clave es `_ALL_`/no simple, o si la lista de direcciones no es válida y paralela a las claves.

#### Scenario: Sort que necesita el esquema completo

- **WHEN** PROC SORT usa `BY _ALL_`
- **THEN** queda pendiente porque el traductor no puede enumerar los campos sin el esquema de entrada.
