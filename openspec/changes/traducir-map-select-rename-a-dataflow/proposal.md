# Proposal

## Why

La IR final fusiona con frecuencia `RENAME` y `KEEP` dentro de un solo operador `map`. El adaptador actual presenta ese contenedor completo como pendiente y no expone los componentes DataFlow correspondientes. Desplegar los pasos demostrados en nodos ordenados permite que el traductor cubra el flujo real sin duplicar el parser SAS.

## What Changes

- Expandir los pasos lineales de `map` a nodos lógicos DataFlow individuales con enlaces internos ordenados.
- Mapear `select` y `rename` al candidato documentado `Select fields`, conservando parámetros y evidencia y dejando los casos incompletos parciales o pendientes.
- Conservar como nodos pendientes los pasos internos sin mapeo implementado y los mapas con ramas.
- Remapear las aristas externas del contenedor al primer y último nodo emitidos.
- Añadir pruebas de compilación SAS, preservación de enlaces, pasos pendientes e inmutabilidad.
- No serializar `.dfw`, llamar a Qlik ni alterar el validador del tenant.

## Historias de usuario

### Historia 1

Como responsable del migrador, quiero traducir los pasos `RENAME` y `KEEP` fusionados en la IR a componentes `Select fields` ordenados, para que el flujo DataFlow conserve las transformaciones del SAS.

- Criterio de aceptación: dado un DATA step con `RENAME a=b` y `KEEP b`, el traductor emite `Source → Select fields (rename) → Select fields (keep) → Target` y conserva los parámetros/evidencia.
- Criterio de aceptación: si `SELECT` usa modo `drop` y no se conoce el esquema de entrada, el nodo queda pendiente con motivo y no inventa campos.
- Criterio de aceptación: los pasos no implementados y mapas ramificados se conservan pendientes, con sus datos y enlaces.
- Criterio de aceptación: el grafo IR original no se modifica.

## Capabilities

### New Capabilities

- `qlik-dataflow-mapping`: la Historia 1 cubre la expansión ordenada de los pasos de `map` y el mapeo inicial de `select`/`rename`.

### Modified Capabilities

- Ninguna.

## Impact

- Extiende `src/sgm/qlik_dataflow.py` y `tests/unit/test_qlik_dataflow.py`.
- Actualiza la especificación OpenSpec de mapeo DataFlow.
- Sin dependencias nuevas, CLI, frontend, llamadas Qlik, cambios al validador del tenant ni modificaciones a Talend.
