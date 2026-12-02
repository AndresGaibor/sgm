# Design

## Context

Véase `proposal.md` y `specs/sas-to-qlik-dataflow/spec.md`. Las expresiones SAS admiten tres ramas o una rama adicional para condición missing; la conversión actual de expresiones no resuelve esta semántica.

## Goals / Non-Goals

**Goals:** mapear solamente llamadas completas con identificadores simples y conservar los nodos complejos como pendientes.

**Non-Goals:** inferir esquemas de entrada, convertir literales/expresiones compuestas, validar el conector o ejecutar contra un tenant.

## Decisions

- Emitir `If(IsNull([cond]), [missing], If([cond], [true], [false]))` con cuatro argumentos. Con tres, usar `[false]` para la rama de condición missing, como indica la referencia SAS. El nombre de función define el tipo de salida SAS, pero no se inventa tipo de entrada.
- Resolver `IFN` e `IFC` en el mapeador de asignaciones, antes de la traducción genérica. Usar identificadores simples y producir referencias entre corchetes; una lista de argumentos anidada no se analiza parcialmente.
- Mantener estado parcial y señalar que la carga del missing numérico SAS, los tipos de ramas y la longitud IFC deben validarse con el conector real.
- Se descarta mapear solo a `If(cond, true, false)`, porque no representa de manera explícita la condición missing de SAS. No se introduce parser general de expresiones ni dependencia nueva.

## Risks / Trade-offs

- [Riesgo] Los missing SAS pueden transformarse de manera distinta a Qlik `NULL` en origen → nodo parcial y nota de validación; no se declara equivalencia completa.
- [Riesgo] Ramas con tipos incompatibles o longitud IFC inferida podrían variar → aceptar solo identificadores explícitos y dejar pendiente la compatibilidad efectiva de tipos/longitud.

## Migration Plan

Sin migración de datos. La reversión consiste en retirar el patrón y sus pruebas.

## Open Questions

Ninguna que cambie este alcance. La representación missing del origen queda como limitación explícita, no como premisa resuelta.

## Ingeniería

- Alternativas consideradas: usar `If` directamente o añadir parsing general. Se descartan por perder la rama missing o ampliar el alcance más allá de los casos simples.
- Dependencias: ninguna nueva. El traductor genera el payload `.dfw` local sin conexión externa.
- Frontera Talend: no se modifica ni se usa `src/sgm/backend_talend/`.

## Pruebas

- Agregar primero pruebas unitarias para ambas aridades de `IFN`/`IFC` y rechazo de llamadas anidadas; comprobar expresiones exactas y estado parcial.
- Verificar que los cuatro casos L4 se serializan y que los compuestos siguen pendientes; anotar si el oráculo los omite.
- Ejecutar `uv run ruff check .` y `uv run python tools/ci.py` para regresiones de corpus, formato `.dfw` y métricas.
