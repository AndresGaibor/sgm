# Proposal

## Why

El corpus conserva casos de texto simples que el traductor mantiene pendientes: `LENGTH`/`LENGTHN` y condiciones DATA step `IN`/`NOT IN` con literales. SAS define la longitud excluyendo blancos finales y los estados de `IN`; Qlik ofrece `Len`, `RTrim` y `Match` sensibles a mayúsculas en campos calculados.

## What Changes

- Traducir `LENGTH(campo)` y `LENGTHN(campo)` simples con fórmulas que ajustan blancos y missing SAS.
- Traducir condiciones de asignación `campo IN/NOT IN` con 1–5 literales de texto ASCII seguros mediante `Match`.
- Mantener estado parcial y rechazar `LENGTHC`, listas numéricas/vacías/demasiado largas, literales inseguros y expresiones compuestas.

## Impact

Afecta expresiones DataFlow, pruebas, catálogo de equivalencias y `PROGRESS.md`. No añade dependencias ni usa el tenant.
