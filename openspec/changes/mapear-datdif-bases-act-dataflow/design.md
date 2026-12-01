# Design

## Context

`_qlik_expression` ya reconoce expresiones simples de fechas y aritmética. Los vectores SAS del corpus muestran que para `DATDIF` con bases ACT el resultado son días calendario; Qlik opera fechas como números de días y permite restarlas.

## Goals / Non-Goals

**Goals:** reconocer solo campos simples y las bases ACT explícitas documentadas; preservar evidencia y emitir estado parcial.

**Non-Goals:** mapear `30/360`, `AGE`, bases dinámicas, fechas escritas como texto, funciones anidadas, fechas faltantes o declarar equivalencia completa.

## Decisions

- Emitir `[fin] - [inicio]`: las épocas SAS y Qlik difieren por una constante, que se cancela al restar dos seriales en días.
- Aceptar únicamente `ACT/ACT`, `ACT/360` y `ACT/365`, que se observan en el corpus y comparten el conteo de días calendario según la referencia SAS.
- Conservar `30/360` pendiente porque requiere ajustes por fin de mes y no equivale a restar seriales.
- Mantener parcial por falta de prueba en Qlik real y por no conocer el tipo/representación de las columnas en todo origen.

## Risks / Trade-offs

- Fechas como texto o timestamp pueden interpretarse distinto o aportar fracciones de día → nota parcial; solo fecha/serial numérico en unidades de días es el alcance pretendido.
- Missing/NULL y tipos de entrada no están validados → conservar el estado parcial y la nota explícita.

## Pruebas

Las pruebas cubren las tres bases aceptadas, formas fuera del subconjunto y serialización local `.dfw`. La comparación diferencial de 388 casos debe mostrar los tres vectores ganados y ninguna regresión.
