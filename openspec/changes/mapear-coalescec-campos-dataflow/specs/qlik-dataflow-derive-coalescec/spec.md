# Qlik DataFlow derive COALESCEC

## ADDED Requirements

### Requirement: Selección de texto no missing

El traductor SHALL convertir `COALESCEC` con dos o tres identificadores simples en un campo `Calculate fields` que preserve el orden SAS y devuelva el primer campo que no sea NULL, vacío ni solo espacios. El resultado MUST permanecer parcial, conservar la asignación de origen y no aplicar `Trim` al valor seleccionado.

#### Scenario: Dos campos de texto

- WHEN `resultado=COALESCEC(texto_1, texto_2)` aparece como asignación SAS
- THEN la expresión Qlik elige `texto_1` cuando tiene contenido y `texto_2` cuando el primero es NULL, vacío o solo espacios.

#### Scenario: Tres campos y primer argumento missing

- WHEN `resultado=COALESCEC(texto_1, texto_2, texto_3)` aparece como asignación SAS
- THEN la expresión Qlik examina los campos en ese orden y devuelve el campo original elegido sin recortarlo.

#### Scenario: Todos los argumentos están missing

- WHEN todos los campos de una asignación `COALESCEC` de dos o tres campos son NULL, vacíos o solo espacios
- THEN la expresión Qlik devuelve una cadena de longitud cero.

#### Scenario: Forma fuera del subconjunto

- WHEN `COALESCEC` tiene un literal, argumento compuesto, un argumento o más de tres argumentos
- THEN el traductor conserva la asignación como `Pending:derive`.
