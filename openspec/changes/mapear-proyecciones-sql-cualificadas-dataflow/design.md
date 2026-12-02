# Design

## Context

Véase `proposal.md` para el motivo y `specs/sas-to-qlik-dataflow/spec.md` para el contrato observable. El adaptador ya convierte proyecciones simples de `PROC SQL` a `Select fields` y el serializador local ya emite ese procesador.

## Goals / Non-Goals

**Goals:** resolver el calificador de una columna únicamente con la identidad del dataset de la única lectura disponible; preservar orden y alias.

**Non-Goals:** soportar alias declarados en `FROM`, proyecciones con varias entradas, campos calculados, validar esquema real o afirmar equivalencia semántica en tenant.

## Decisions

- Comparar el identificador anterior al punto con el último segmento del dataset de entrada, ignorando mayúsculas/minúsculas. La IR conserva nombres como `WORK.tabla`; el SAS SQL admite columnas cualificadas y explica que la cualificación evita referencias ambiguas (SQL Procedure User's Guide, pp. 40 y 99).
- Reutilizar el mapeo existente de `Select fields`, transformando `tabla.campo` en origen `campo`; mantener estado parcial y no convertir las referencias sin correspondencia.
- No resolver alias distintos del nombre del dataset: no están representados por esta comprobación mínima de la IR.
- Alternativa descartada: quitar cualquier prefijo antes del punto. No prueba qué tabla aporta el campo y podría seleccionar la columna equivocada.

## Risks / Trade-offs

- [Riesgo] El dataset puede no tener la columna indicada o Qlik puede exponer un esquema distinto → el estado parcial y la nota de validación permanecen.
- [Riesgo] El nombre de un alias SQL podría coincidir accidentalmente con el dataset → solo se acepta igualdad exacta del identificador simple, sin normalizar más que mayúsculas/minúsculas.
- [Trade-off] La métrica de `.dfw` serializable puede no subir si el programa conserva otros pendientes → reportar tanto el conteo global como los nodos afectados.

## Migration Plan

No hay migración. Para revertir el cambio, revertir el commit local del hito.

## Ingeniería

- Alternativas: remover calificadores sin comprobarlos o soportar alias/joins. Se descartan por riesgo de asociar el campo a otra tabla y por falta de datos de alias en el contrato usado aquí.
- Dependencias: ninguna nueva; se reutilizan `Select fields` y el adaptador `.dfw` existente.
- Frontera Talend: no se importan ni modifican módulos de `src/sgm/backend_talend/`.

## Pruebas

- Pruebas unitarias: dataset coincidente, calificador no coincidente, alias de salida preservado y compatibilidad con proyecciones sin cualificar.
- Medición del serializador local sobre los 388 casos y comparación con la línea base 120/388; no se interpreta como equivalencia semántica.
- Verificación integral con `uv run python tools/ci.py`, que ejecuta Ruff, pruebas y cruces/oráculo del corpus.
