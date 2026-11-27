# Proposal

## Why

El corpus mantiene `TRIM(campo)` como `Pending:derive`, aunque SAS y Qlik documentan una operación directa para quitar blancos finales. Mapear el caso escalar simple permite traducir una forma común sin confundirla con `STRIP`, que también quita los blancos iniciales.

## What Changes

- Traducir únicamente `TRIM(campo_simple)` a `RTrim([campo])` como campo calculado parcial.
- Mantener compuestos, anidados y otras firmas pendientes.
- Documentar que el comportamiento SAS para missing (devuelve un blanco) y la longitud de la salida aún requieren validación en Qlik.

## Historias de usuario

### Historia 1

Como usuario del traductor SAS→Qlik DataFlow, quiero mapear `TRIM` sobre una columna simple, para reducir expresiones pendientes preservando los blancos iniciales.

Criterios de aceptación:

- `TRIM(campo)` produce `RTrim([campo])` con estado parcial.
- `TRIM` dentro de concatenaciones o con argumentos compuestos sigue pendiente.
- El nodo conserva evidencia y declara los límites pendientes de missing/NULL y longitud.

## Capabilities

### New Capabilities

- `sas-string-functions-dataflow`: cubre la Historia 1 y define traducciones conservadoras de funciones SAS de texto.

### Modified Capabilities

- Ninguna.

## Impact

Se ajustan la expresión candidata en `src/sgm/qlik_dataflow_basic.py`, pruebas unitarias, catálogo y `PROGRESS.md`. Sin cambios de dependencia, contrato `.dfw`, backend Talend ni conexión a tenant.
