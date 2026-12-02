# Design

## Context

Véase `proposal.md` y `specs/sas-to-qlik-dataflow/spec.md`. El corpus contiene el caso L4 `l4_102_vec_left_sin_literales`, hoy no serializable por una derivación pendiente.

## Goals / Non-Goals

**Goals:** mapear la llamada simple y preservar, en la expresión emitida, la cantidad de blancos iniciales como blancos finales.

**Non-Goals:** resolver longitud del esquema desde el conector, soportar argumentos compuestos o declarar equivalencia verificada en Qlik.

## Decisions

- Emitir `LTrim([campo]) & Repeat(' ', Len([campo]) - Len(LTrim([campo])))`. SAS LEFUNCTIONSREF pp. 1178–1179 indica que `LEFT` mueve blancos iniciales al final y no cambia el largo. Qlik documenta que `LTrim` quita los blancos iniciales y conserva los finales, que `Repeat` replica texto, que `&` concatena, y permite estas funciones en `Calculate fields`.
- Limitar a identificador simple; alternativa descartada: aceptar cualquier expresión porque sería necesario analizarla y probar recursivamente sus tipos y precedencia.
- Mantener el resultado parcial: el esquema real y la conservación de espacios por el conector no se han validado con tenant.

## Risks / Trade-offs

- [Riesgo] El conector puede recortar blancos finales antes de evaluar `LEFT` → estado parcial y nota explícita; requerir datos de entrada que preserven espacios para validación.
- [Riesgo] `Len` puede medir texto distinto al largo SAS en algunos tipos/codificaciones → restringir a campo simple, registrar límite y no certificar equivalencia completa.

## Migration Plan

No hay migración. Revertir el commit local del hito revierte el mapeo.

## Ingeniería

- Alternativa descartada: emitir solo `LTrim`, pues SAS mueve los blancos iniciales al final y conserva el largo; `LTrim` por sí sola perdería esos blancos.
- Dependencias: ninguna; se usan funciones y el operador de texto ya disponibles en Qlik DataFlow.
- Frontera Talend: no se toca ni importa `src/sgm/backend_talend/`.

## Pruebas

- TDD: el caso `LEFT(TEXTO)` debe pasar de `Pending:derive` a `Calculate fields`; los argumentos compuestos continúan pendientes.
- Verificar la fórmula que conserva el número de espacios iniciales, serializar el resultado como `calculate-fields` y correr el oráculo SAS del caso L4.
- Medir los 388 casos y ejecutar `uv run python tools/ci.py` para prevenir regresiones.
