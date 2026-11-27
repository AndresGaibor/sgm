# Design

## Context

El flujo actual resuelve derivaciones escalares mediante `_qlik_expression` y serializa el resultado en `Calculate fields`. SAS LEFUNCTIONSREF p. 1458 define `REPEAT(argument,n)` como `n+1` copias; Qlik Help documenta `Repeat(text,repeat_count)` como el número indicado de copias y lo incluye en expresiones de campos calculados.

## Goals / Non-Goals

**Goals:** aceptar exclusivamente un campo simple y un contador entero literal no negativo, ajustando el contador en uno.

**Non-Goals:** soportar literales/campos fuente complejos, expresiones anidadas, contadores dinámicos ni certificar la equivalencia de valores missing/NULL y longitudes en el motor Qlik.

## Decisions

- Añadir una expresión regular acotada a `_qlik_expression`; esta función ya sirve al camino de asignaciones y SQL.
- Emitir `Repeat([campo], int(n) + 1)`, que hace explícita la diferencia entre el conteo SAS y Qlik. El campo fuente del grafo contiene solo la columna utilizada.
- Dejar las demás formas en la ruta existente de pendiente. No usar el procesador Strings porque no representa directamente la repetición de una columna por registro con el contador de la expresión.

## Risks / Trade-offs

- [Límites de longitud, blancos finales, missing/NULL o interpretación de campo] → conservar estado parcial y documentar que falta ejecución en DataFlow real.
- [Conteos literales grandes generan cadenas extensas] → este cambio mantiene la sintaxis SAS literal; límites de recursos del motor no se afirman como validados.

## Ingeniería

La frontera permanece en `src/sgm/qlik_dataflow_basic.py`; el backend Talend no participa y no recibe cambios. No se requieren dependencias nuevas. Se consideran pruebas unitarias focales y recuento diferencial del corpus de 388 programas; el cierre integral usa `uv run python tools/ci.py`.

## Pruebas

Las pruebas unitarias cubrirán contadores 0 y 2, normalización del nombre de función, referencias de campo, estado parcial, y rechazo de campo compuesto y contadores negativos, decimales o dinámicos. La prueba de corpus comparará antes/después la serialización local de los mismos 388 casos y reportará regresiones y nuevos casos. `tools/ci.py` comprobará suite, Ruff, cruces, oráculo y tablero.

## Migration Plan

No hay migración de datos ni cambio del contrato `.dfw`. El rollback consiste en retirar el patrón y su prueba.
