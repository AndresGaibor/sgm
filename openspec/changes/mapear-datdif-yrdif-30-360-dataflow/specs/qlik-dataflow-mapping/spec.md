# Spec Delta

## Purpose

Define los límites para emitir como expresiones de Qlik DataFlow las diferencias de fechas SAS `DATDIF` y `YRDIF` cuya base literal es `30/360`.

## ADDED Requirements

### Requirement: Mapear diferencias SAS con base 30/360

El traductor SHALL emitir como `Calculate fields` las asignaciones `DATDIF` y `YRDIF` con dos campos simples y base literal `'30/360'`. SHALL conservar las reglas SAS de orden temporal, último día de febrero y días 31; SHALL dividir el resultado de `YRDIF` entre 360. El nodo MUST permanecer `parcial` mientras no se demuestren el tipo de los campos, la semántica missing/NULL y la ejecución en Qlik DataFlow.

#### Scenario: DATDIF con fechas de fin de mes

- **WHEN** se traduce `DATDIF(inicio, fin, '30/360')` con dos campos simples
- **THEN** la expresión cuenta días en base 30/360 aplicando las reglas SAS de febrero y día 31, conserva la asignación original y el nodo queda parcial.

#### Scenario: YRDIF conserva la fracción 30/360

- **WHEN** se traduce `YRDIF(inicio, fin, '30/360')` con dos campos simples
- **THEN** la expresión divide el conteo 30/360 por 360, conserva la asignación original y el nodo queda parcial.

### Requirement: Mantener pendientes las diferencias fuera del subconjunto

El traductor SHALL conservar como `Pending:derive` las bases dinámicas, los argumentos compuestos, `YRDIF` sin base y las bases no admitidas por el conversor.

#### Scenario: Base dinámica o argumento compuesto

- **WHEN** `DATDIF`/`YRDIF` recibe una base dinámica o una fecha compuesta
- **THEN** el traductor conserva la asignación como pendiente con su evidencia y no emite una expresión Qlik supuesta.
