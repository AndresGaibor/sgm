# Design

## Context

El adaptador Qlik ya reconoce `SUBSTR(campo, posición, longitud)` y lo emite mediante `Mid`; el serializador ya admite `Calculate fields`.

## Goals / Non-Goals

**Goals:** ampliar el reconocedor existente a `SUBSTRN` bajo los mismos límites positivos y comprobar el corpus.

**Non-Goals:** mapear `SUBSTRN` sobre campos numéricos como equivalencia confirmada, corregir charset, o aceptar longitud omitida y expresiones.

## Decisions

- Reutilizar exactamente la forma de salida `Mid` y exigir campo simple más posición y longitud enteras positivas.
- Mantener el nodo parcial y añadir notas para la semántica propia de `SUBSTRN`, la conversión `BEST32.` de argumentos numéricos, charset y missing/NULL.
- Alternativa descartada: aceptar posiciones/longitudes no positivas u omitidas, porque SAS `SUBSTRN` permite resultado vacío/corte en el inicio mientras la conducta Qlik necesita validación específica.

## Risks / Trade-offs

- [Campos numéricos se convierten a caracteres mediante `BEST32.` en SAS] → el candidato se mantiene parcial y la nota exige comprobar el formato de entrada.
- [SAS SUBSTRN es SBCS, Qlik puede procesar otras longitudes de caracteres] → no se afirma compatibilidad multibyte.
- [Missing/NULL difiere entre SAS y Qlik] → se mantiene como validación pendiente.

## Ingeniería

- Cambio localizado en el reconocedor Qlik, pruebas, catálogo y `PROGRESS.md`; sin cambios de IR o serialización.
- No hay dependencia nueva; `src/sgm/backend_talend/` queda intacto.

## Pruebas

- TDD: traducciones positivas y negativas de posición, longitud y argumentos.
- Medición diferencial en los 388 casos y `uv run python tools/ci.py` para descartar regresiones.

## Migration Plan

No requiere migración; revertir el commit local revierte el mapeo.
