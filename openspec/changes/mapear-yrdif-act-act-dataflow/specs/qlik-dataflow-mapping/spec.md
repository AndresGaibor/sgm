# Spec Delta

## Purpose

Define el mapeo conservador de YRDIF con base ACT/ACT a expresiones de Qlik DataFlow.

## ADDED Requirements

### Requirement: Mapear YRDIF ACT/ACT por año calendario

El traductor SHALL convertir `YRDIF(inicio, fin, 'ACT/ACT')` con dos campos simples a `Calculate fields`. La expresión SHALL sumar la porción de días de cada año común dividida entre 365 y la de cada año bisiesto dividida entre 366, también con fechas invertidas. El nodo MUST quedar `parcial` hasta confirmar tipos, seriales, missing/NULL y ejecución real.

#### Scenario: Intervalo que atraviesa año bisiesto

- **WHEN** se traduce YRDIF ACT/ACT con campos simples cuyo rango atraviesa año común y bisiesto
- **THEN** la expresión cuenta los días de cada año con su denominador respectivo, conserva asignación/evidencia y queda parcial.

#### Scenario: Fechas en orden inverso

- **WHEN** el campo de fin contiene una fecha anterior al campo de inicio
- **THEN** la fórmula conserva la magnitud calculada y devuelve su signo negativo.

### Requirement: Mantener pendientes otras bases y formas

El traductor SHALL mantener como `Pending:derive` YRDIF con AGE, base omitida/dinámica o argumentos compuestos.

#### Scenario: Base o argumento no acotado

- **WHEN** YRDIF usa AGE o no tiene dos campos simples con base literal ACT/ACT
- **THEN** el traductor no emite una fórmula supuesta y conserva la asignación pendiente.
