# Design

## Context

`_qlik_expression` reconoce una lista cerrada de expresiones escalares. `Calculate fields` ya serializa expresiones Qlik y el catálogo oficial de Qlik para campos calculados incluye las siete funciones candidatas.

## Goals / Non-Goals

**Goals:** mapear únicamente una llamada de una función enumerada sobre un identificador simple y medir desbloqueos reales.

**Non-Goals:** validar tipos, convertir dominios inválidos, afirmar equivalencia de missing/NULL o añadir funciones con múltiples argumentos.

## Decisions

- Usar una tabla cerrada SAS→Qlik: `ABS→Fabs`, `CEIL→Ceil`, `FLOOR→Floor`, `SQRT→Sqrt`, `LOG→Log`, `EXP→Exp`, `SIGN→Sign`.
- Aceptar solo el campo simple dentro de paréntesis; cualquier anidamiento o expresión queda en la ruta previa.
- Mantener `Calculate fields` parcial y sus notas/evidencia existentes; no inferir que el campo es numérico por su nombre.
- Alternativa descartada: traducir todas las funciones matemáticas o llamadas anidadas con regex general, porque ampliaría la sintaxis sin probar argumentos ni dominios.

## Ingeniería

- Cambiar solo el reconocedor central de expresiones de DataFlow y aprovechar `_derive_nodes`; no se altera el contrato de `.dfw` ni sus consumidores.
- La frontera con `src/sgm/backend_talend/` permanece intacta; esta ruta Qlik no llama al backend Talend.
- Riesgo: funciones sobre NULL/missing o valores fuera del dominio pueden diferir. Mitigación: nodo parcial, notas de límites, tests sintácticos y espera de validación real antes de promover el estado.
- Riesgo: diferencia de redondeo/floating point. Mitigación: no incluir `INT` ni funciones no enumeradas en este cambio.
- Dependencias: ninguna nueva.

## Pruebas

- Pruebas unitarias parametrizadas para las siete funciones, campos simples, evidencia y estado parcial.
- Regresiones de llamada anidada, argumento compuesto y función no admitida.
- Medición comparativa de `.dfw` serializables en 388 casos y ejecución integral de `uv run python tools/ci.py`.

## Migration Plan

No requiere migración. La reversión consiste en revertir el commit local del hito.
