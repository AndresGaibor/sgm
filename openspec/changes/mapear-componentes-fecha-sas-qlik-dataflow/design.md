# Design

## Context

El reconocedor Qlik ya cubre expresiones escalares y usa 21916 para pasar del serial SAS al serial Qlik. `Calculate fields` admite las funciones de fecha requeridas, incluido `Ceil`.

## Goals / Non-Goals

**Goals:** representar cuatro extractores de fecha sobre un campo y medir el aumento exacto en los 388 casos.

**Non-Goals:** interpretar DATEPART/TODAY/DATE o decidir si un campo es fecha o datetime. `WEEKDAY` se excluyó en el Hito 336 y su convención se resolvió para seriales SAS simples en [Hito 356](../../mapear-weekday-sas-qlik-dataflow/design.md).

## Decisions

- Emitir `Year`, `Month` y `Day` sobre `[campo] + 21916`; Qlik interpreta así el serial de la fecha SAS como fecha Qlik.
- Expresar el trimestre SAS 1–4 como `Ceil(Month([campo] + 21916) / 3)`. Se descarta `Quarter()` porque Qlik devuelve un valor dual de trimestre y el requisito SAS es un entero 1–4.
- Reconocer solo un identificador de argumento; expresiones anidadas y compuestas quedan pendientes.
- En el Hito 336 se excluyó `WEEKDAY` porque SAS numera 1–7 y Qlik expone 0–6; el Hito 356 añade una conversión con offset SAS/Qlik y primer día explícito (ver cambio enlazado arriba).

## Risks / Trade-offs

- [La entrada puede ser fecha datetime o un serial no fecha] → notas del nodo declaran que el tipo de campo debe validarse; el estado no sube de parcial.
- [Qlik `Month` devuelve dual y puede mostrar el nombre del mes] → se documenta el límite de representación; no se considera equivalencia de texto.
- [Missing/NULL e inválidos pueden diferir] → se mantienen pendientes y se solicita validación real antes de promover semántica.

## Ingeniería

- El cambio afecta solo el reconocedor Qlik, sus pruebas, el catálogo y `PROGRESS.md`; no altera la IR ni el `.dfw`.
- Sin dependencias nuevas. La frontera con `src/sgm/backend_talend/` permanece intacta.

## Pruebas

- TDD para las cuatro expresiones y para formas anidadas/compuestas/`WEEKDAY` fuera del subconjunto.
- Medición diferencial del corpus y `uv run python tools/ci.py` para verificar regresiones.

## Migration Plan

No requiere migración; puede revertirse con el commit local del hito.
