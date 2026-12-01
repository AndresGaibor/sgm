# Design

## Context

La referencia SAS define `YRDIF` con `ACT/360` como días transcurridos divididos entre 360 y con `ACT/365` entre 365. La diferencia de dos seriales Qlik en días da los días transcurridos cuando ambos valores son fechas compatibles.

## Goals / Non-Goals

**Goals:** reconocer dos campos simples y una de las dos bases constantes.

**Non-Goals:** aproximar `ACT/ACT` con un solo denominador, implementar ajustes `30/360` o la edad `AGE`, aceptar base omitida/dinámica ni inferir tipos.

## Decisions

- Emitir `([fin] - [inicio]) / 360` o `/ 365` según la base literal.
- Exigir base explícita y emparejar sus comillas; mantener las otras bases como pendientes.
- Conservar estado parcial por semántica de fechas faltantes, tipo del origen y falta de ejecución real.

## Risks / Trade-offs

- La resta requiere valores numéricos de fechas en días; textos, timestamps o escalas diferentes pueden cambiar el resultado → anotar el requisito y no elevar el estado.
- SAS y Qlik pueden manejar NULL/missing de manera diferente → equivalencia total pendiente.

## Pruebas

Prueba unitaria de ambas bases y formas pendientes, prueba de serialización local y comparación diferencial del corpus sin regresiones.
