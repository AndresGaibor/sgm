# Design

## Context

`_qlik_expression` es el conversor compartido por derivaciones y proyecciones calculadas. SAS documenta `INDEX(source,excerpt)` como búsqueda desde la izquierda, posición 1-based, resultado cero si no encuentra y restricción SBCS (LEFUNCTIONSREF p. 1051). Qlik documenta `Index(text,substring[,count])`, el mismo origen de posición y el comportamiento sensible a mayúsculas en su catálogo de funciones calculadas.

## Goals / Non-Goals

**Goals:** aceptar campo simple y literal ASCII no vacío con dos argumentos.

**Non-Goals:** literales dinámicos, llamadas con tres o más argumentos, substrings vacíos, charset no SBCS, missing/NULL o afirmación de equivalencia completa.

## Decisions

- Reconocer `INDEX(campo,'literal')` con regex cerrado y emitir `Index([campo], 'literal')`.
- Limitar literales a ASCII imprimible, no vacíos y sin comillas simples/dobles para evitar escapado o colación no revisados.
- Mantener el estado parcial y la ruta de pendiente existente para todo lo demás.

## Risks / Trade-offs

- [El tipo, charset real y valores missing/NULL de entrada pueden alterar resultados] → marcar parcial y excluir entradas no ASCII.
- [La serialización local no ejecuta Qlik] → medir solo aceptación estructural, dejando prueba de motor pendiente.

## Ingeniería

El cambio reutiliza `_qlik_expression` y no modifica `src/sgm/backend_talend/`; no agrega paquetes.

## Pruebas

TDD para resultado/estado/evidencia con literal, rechazo de vacío/no ASCII/campo compuesto y preservación del caso sensible a mayúsculas del corpus. Medición diferencial en los 388 casos y `uv run python tools/ci.py` para el cierre.
