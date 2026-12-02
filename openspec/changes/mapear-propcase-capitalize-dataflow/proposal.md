# Proposal

## Why

El caso de corpus `l4_132_vec_propcase_sin_literales` demuestra `PROPCASE` en una asignación de texto simple. DataFlow permite `Capitalize` en expresiones de campo calculado y sus ejemplos documentan palabras separadas por espacios e incluso guiones.

## What Changes

- Traducir únicamente `PROPCASE(campo_simple)` a `Capitalize([campo])`.
- Mantener argumentos compuestos y delimitadores explícitos pendientes.
- Marcar el resultado parcial: la guía de Qlik no enumera todos los límites de palabra; locale, charset, TRANTAB y missing/NULL no se validan aquí.

## Impact

Afecta el conversor de expresiones, pruebas, catálogo SAS y `PROGRESS.md`. No añade dependencias ni conecta al tenant.
