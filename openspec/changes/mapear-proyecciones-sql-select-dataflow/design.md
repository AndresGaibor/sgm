# Design

## Context

El mapeador ya convierte selección/renombrado IR con esquema conocido y el adaptador `.dfw` ya acepta `Select fields` con pares. En 25 operaciones del corpus, una proyección explícita simple de `PROC SQL` tiene una única entrada inmediata `read`; el mapeador actual la conserva como `Pending:derive`.

## Goals / Non-Goals

**Goals:** reutilizar `Select fields`, preservar orden y alias explícitos, rechazar formas ambiguas y medir el efecto en los 388 casos.

**Non-Goals:** traducir expresiones calculadas, confirmar semántica de tipos/missing en tenant, crear/importar DataFlows mediante API o modificar el backend Talend.

## Decisions

- Reconocer solo `derive` con `origin == "proc_sql_work"`, lista no vacía de asignaciones `origin == "columna"`, nombres origen/destino simples y únicos, y una única entrada inmediata `read`.
- Construir `names` con los campos de origen en el orden SAS y `pairs` únicamente para los alias cuyo nombre de salida difiere. No usar el esquema de una unión ni inferir nombres.
- Mantener `Select fields` con estado `parcial`, evidencia del operador y nota que indica que falta validación en DataFlow real.
- No cambiar el reconocimiento especializado ya existente de `SELECT DISTINCT`; ni las derivaciones de DATA step.
- Alternativas descartadas: emitir `Calculate fields` para las copias de campo (no preserva selección de esquema con la misma claridad); mapear proyecciones tras join/union (nombres potencialmente ambiguos); mapear toda expresión SQL (requiere equivalencias de función y tipos fuera del alcance).

## Ingeniería

- Reutilizar el contrato lógico existente `Select fields` y el emisor `field-selector`; no se agregan formatos, dependencias ni capas nuevas.
- La frontera con `src/sgm/backend_talend/` permanece intacta: el mapeador Qlik no llama ni importa dicho backend.
- Riesgo: una fuente puede no contener un campo configurado o usar tipos/semánticas incompatibles. Mitigación: exigir nombres simples y origen de lectura demostrado; conservar estado parcial y evidencia, y no llamar equivalencia verificada.
- Riesgo: el porcentaje de `.dfw` local puede confundirse con cobertura semántica. Mitigación: reportar numerador/denominador y aclarar que aceptación local no prueba importación ni ejecución Qlik.
- Dependencias: ninguna nueva; se apoya en `Select fields` y `field-selector` existentes.

## Pruebas

- Añadir pruebas unitarias para selección ordenada, alias, entradas con múltiples predecesores, expresiones calculadas, nombres duplicados y protección de DATA step.
- Verificar que la salida del adaptador `.dfw` configura el `field-selector` y que el grafo IR no se modifica.
- Ejecutar la medición completa del corpus de 388 casos y `uv run python tools/ci.py`; confirmar que no disminuye la cantidad de casos serializables ni aparecen `.dfw` inválidos.

## Migration Plan

No requiere migración de datos. Reversión: revertir el commit local del hito, manteniendo los artefactos de corpus previos.
