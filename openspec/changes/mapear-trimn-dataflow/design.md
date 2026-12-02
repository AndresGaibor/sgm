# Design

## Context

Véase `proposal.md` y `specs/sas-to-qlik-dataflow/spec.md`. El traductor ya emite `RTrim` para `TRIM(campo_simple)`; el corpus contiene una forma `TRIMN` simple pendiente.

## Goals / Non-Goals

**Goals:** reutilizar la traducción de `RTrim` solo para un identificador simple y marcar explícitamente sus límites.

**Non-Goals:** determinar el formato missing/NULL del conector, modelar longitudes fijas SAS o validar ejecución tenant.

## Decisions

- Reconocer `TRIMN(campo_simple)` como `RTrim([campo])`; SAS LEFUNCTIONSREF p. 1627 define el recorte final y el largo cero cuando la expresión es missing. Qlik documenta `RTrim` como eliminador de blancos finales y lo incluye en las funciones de `Calculate fields`.
- Reutilizar el conversor de funciones de texto existente, manteniendo `TRIMN` dentro del patrón de llamada simple. Argumentos compuestos siguen pendientes.
- Marcar el nodo parcial: Qlik puede representar la entrada como NULL o cadena vacía y una asignación SAS puede volver a rellenar el destino de longitud fija.
- Alternativa descartada: tratarlo como completamente equivalente a `TRIM`, porque SAS distingue que TRIMN devuelve longitud cero en blanco y TRIM devuelve un blanco.

## Risks / Trade-offs

- [Riesgo] NULL Qlik y string vacío no son intercambiables → nota parcial y validación futura con conector conocido.
- [Riesgo] Longitud fija de destino SAS puede añadir blancos después de la función → no inferir ni emitir longitud sin esquema demostrado.

## Migration Plan

No hay migración; revertir el commit local elimina el mapeo.

## Ingeniería

- Alternativas consideradas: emitir `Trim`, rechazar todos los campos en blanco o crear una función auxiliar. Se reutiliza `RTrim` porque solo debe quitar espacios finales; no se agregan wrappers ni dependencias.
- Dependencias: ninguna nueva; funciones documentadas de Qlik Analytics DataFlow.
- Frontera Talend: no se importa ni se modifica `src/sgm/backend_talend/`.

## Pruebas

- TDD: probar que `TRIMN(campo)` inicialmente queda pendiente y mapear solo después; compuesto permanece pendiente.
- Verificar que el serializador local emite `calculate-fields` con `RTrim` y correr oráculo del caso L4.
- Medir corpus de 388 y ejecutar `uv run python tools/ci.py` para validar ausencia de regresiones.
