# Qlik DataFlow derive COALESCEC literal

## ADDED Requirements

### Requirement: Valor fallback de texto

El traductor SHALL convertir `COALESCEC` con un identificador simple seguido por un literal ASCII imprimible no vacío a `Calculate fields`. La expresión MUST seleccionar el literal cuando el campo sea NULL, vacío o solo espacios; si contiene texto, MUST devolver el valor original sin recortarlo. El nodo SHALL conservar estado parcial y la asignación SAS fuente.

#### Scenario: Campo missing con literal por omisión

- WHEN `resultado=COALESCEC(ciudad, 'SIN CIUDAD')` aparece como asignación SAS
- THEN Qlik devuelve `SIN CIUDAD` si `ciudad` es NULL, vacío o solo espacios, y devuelve `ciudad` sin modificar en otro caso.

#### Scenario: Literal fuera del subconjunto de escape

- WHEN el literal está vacío, contiene comillas embebidas o el campo es compuesto
- THEN la asignación permanece como `Pending:derive`.
