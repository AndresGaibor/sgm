# Design

## Context

`_TEXT_FUNCTIONS` ya resuelve funciones textuales unarias sobre campos simples. La guía SAS local documenta que `TRIM` quita blancos finales y devuelve un blanco si el argumento es missing (LEFUNCTIONSREF p. 1604). Qlik documenta `RTrim` quitando blancos finales y conservando los iniciales; la lista de `Calculate fields` incluye esta función.

## Goals / Non-Goals

**Goals:** emitir `RTrim([campo])` únicamente para el patrón simple unario.

**Non-Goals:** traducir concatenaciones, argumentos no simples, valores missing/NULL o tipos sin esquema; declarar equivalencia completa.

## Decisions

- Reutilizar `_TEXT_FUNCTIONS`, apuntando `TRIM` a `RTrim`; el análisis de campo, referencias y estado parcial queda en la ruta existente.
- Mantener `STRIP` en `Trim`, porque SAS `STRIP` quita ambos lados, mientras SAS `TRIM` conserva los blancos iniciales.
- No mapear la concatenación observada: además del parser distinto, requiere comparar cómo se conserva el blanco que SAS devuelve para missing.

## Risks / Trade-offs

- [Qlik puede representar NULL de forma distinta al blanco SAS] → mantener estado parcial y anotarlo en el nodo.
- [La asignación SAS conserva longitud fija y puede rellenar con blancos] → no afirmar equivalencia de longitud/truncamiento hasta probarlo en Qlik.

## Ingeniería

Cambio limitado a `src/sgm/qlik_dataflow_basic.py`, su prueba focal y documentación. No toca `src/sgm/backend_talend/` ni añade dependencias.

## Pruebas

TDD para conversión simple, preservación de iniciales por `RTrim`, estado/evidencia y rechazo de expresiones anidadas/compuestas. El diferencial del serializador local revisa los 388 casos y regresiones. Cierre con `uv run python tools/ci.py`.
