# Design

## Context

Ver `proposal.md` y `specs/qlik-dataflow-mapping/spec.md`. La pasada `p06_flow_fusion` reemplaza cadenas SAS por un `Operator(kind="map")` con `params["steps"]` ordenados. El adaptador actual emite un solo nodo pendiente para `map`, por lo que oculta sus componentes internos.

## Goals / Non-Goals

**Goals:**

- Expandir mapas con `steps` en nodos DataFlow ordenados y enlaces internos.
- Traducir los pasos `select` y `rename` al candidato documentado `Select fields`.
- Remapear aristas externas sin cambiar dataset labels.
- Preservar pasos sin soporte como nodos pendientes y dejar intacta la IR.

**Non-Goals:**

- Aplanar `map.branches`, joins con múltiples entradas o subgrafos con varias salidas.
- Crear serialización `.dfw`, conectarse al tenant o validar recursos en Qlik.
- Declarar equivalencia de expresiones SAS ni cambiar el componente validador del compañero.

## Decisions

1. **Expansión lineal en el adaptador:** asignar a cada paso interno un ID determinista `<map-id>:step:<ordinal>`. Enlazar pasos consecutivos con dataset `(interno)` y redirigir entradas al primer paso y salidas desde el último. Una forma desconocida o ramificada se conserva como `Pending:map`.
2. **Mapeo parcial con datos IR conservados:** `select` y `rename` se convierten en nodos `Select fields` con parámetros IR copiados. `select keep` queda parcial; `select drop` sin esquema queda pendiente porque Qlik configura una selección positiva de campos. `rename` queda parcial mientras no se configure el esquema completo de salida.
3. **Otros pasos del mapa:** `filter` conserva el comportamiento parcial ya existente; pasos aún no implementados se emiten como `Pending:<kind>` dentro de la secuencia, no se descartan ni se aplanan como un tipo inventado.
4. **Evidencia:** cada paso expandido conserva la evidencia agregada disponible en el operador `map`; el contenedor no expone una lista de evidencias por paso en su interfaz pública.
5. **Alternativas descartadas:** dejar el mapa completo como pendiente pierde componentes ya reconocidos; interpretar `branches` como cadena altera el flujo; leer componentes Talend vincularía el destino nuevo al backend existente.

## Risks / Trade-offs

- [La evidencia del `map` puede abarcar varios pasos] → copiarla sin inventar una asociación más precisa; una futura IR con evidencia por paso puede estrecharla.
- [Los parámetros conservados no son todavía un payload `.dfw`] → mantener el estado parcial/pendiente y separar este grafo lógico de cualquier serializador futuro.
- [El esquema de entrada puede faltar] → `select drop` queda pendiente; no reconstruir la lista de campos por suposición.

## Migration Plan

Cambio aditivo en el adaptador y sus pruebas. No se migran datos ni se alteran artefactos Qlik. Reversión: retirar la expansión de `map` sin afectar compilación SAS ni emisores Talend.

## Ingeniería

- **Alternativas:** modificar `p06_flow_fusion` para impedir fusionar `select`/`rename` se descarta porque cambia el IR común para todos los backends; desactivar la fusión para DataFlow se descarta porque el adaptador puede descomponer el subgrafo de forma local.
- **Riesgos:** una cadena no representa correctamente `branches` o un join con múltiples entradas; ambas formas permanecen pendientes en este hito.
- **Dependencias:** solo biblioteca estándar y modelos IR existentes; no se añade cliente Qlik ni dependencia externa.
- **Frontera Talend:** no se lee `Operator.component`, `backend_talend` ni archivos `.item`.

## Pruebas

- Prueba con `compile_project` sobre DATA step `RENAME` + `KEEP`: orden de nodos, parámetros y dataset labels.
- Prueba para paso interno no implementado, `select drop` sin esquema, mapa con `branches` e inmutabilidad.
- Prueba dirigida: `uv run python -m pytest -q tests/unit/test_qlik_dataflow.py`.
- Cierre: `uv run ruff check .` y `uv run python tools/ci.py`.
