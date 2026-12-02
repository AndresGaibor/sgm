# Proposal

## Why

Algunas proyecciones de `PROC SQL` usan referencias `tabla.columna` aunque provengan de una sola lectura inequívoca. El traductor puede resolver ese calificador cuando coincide con el nombre del dataset de entrada y reutilizar `Select fields`, dejando explícitos los casos que requieren alias o varias entradas.

## What Changes

- Mapear referencias simples `dataset.campo` a `Select fields` solo con una entrada `read` y coincidencia del calificador con el nombre del dataset.
- Mantener pendientes las referencias con calificador no demostrado y las formas calculadas o ambiguas.
- Registrar que el mapeo es parcial: el traductor no valida que el campo exista en el esquema real de Qlik.

## Historias de usuario

### Historia: traducir columnas cualificadas de una sola entrada

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir proyecciones simples `dataset.campo` cuando la única entrada demuestra ese dataset, para evitar pendientes innecesarios sin resolver alias por suposición.

**Criterios de aceptación:**

- Si el calificador coincide sin distinguir mayúsculas con el nombre final del dataset leído y las columnas origen/destino son simples y únicas, el traductor emite `Select fields` en orden y conserva el alias de salida.
- Si el calificador no coincide con el dataset, el traductor conserva `Pending:derive`.
- La proyección permanece parcial y explica que la existencia de columnas y la configuración Qlik no fueron validadas.

## Capabilities

### New Capabilities

- `sas-to-qlik-dataflow`: cubre la ampliación de proyecciones SQL cualificadas de una sola entrada. Cubre la historia «traducir columnas cualificadas de una sola entrada».

### Modified Capabilities

Ninguna.

## Impact

- Código: `src/sgm/qlik_dataflow.py` y `tests/unit/test_qlik_dataflow.py`.
- Documentación: catálogo SAS→DataFlow, `PROGRESS.md` y la especificación de esta capacidad.
- Sin dependencias nuevas, llamadas al tenant, cambios a Talend ni modificación de la estructura `.dfw`.
