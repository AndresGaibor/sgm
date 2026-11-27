# Design

## Context

`_qlik_expression` reconoce expresiones escalares con gramáticas cerradas. `Calculate fields` permite `Num` y Qlik usa `0` para exigir posiciones de dígitos en el código de formato.

## Goals / Non-Goals

**Goals:** convertir solo `PUT(campo, Z2.)` y medir el impacto del corpus.

**Non-Goals:** traducir otros formatos SAS, validar rangos de mes/día o afirmar que el dual Qlik equivale a texto SAS en todos los valores.

## Decisions

- Emitir `Num([campo], '00')`; `Z2.` y el patrón Qlik solicitan dos posiciones con ceros.
- Aceptar solo campo simple y formato literal exacto; no inferir rango de valores por el nombre del campo.
- Mantener el candidato parcial, dado que SAS `Z2.` y Qlik `Num` difieren potencialmente en signo, ancho/overflow, faltantes y texto dual.
- Alternativa descartada: generalizar a cualquier `Zw.d` o formato de fecha/moneda, porque cada formato necesita su propia semántica.

## Risks / Trade-offs

- [Negativos, valores mayores al ancho y redondeo pueden diferir] → mantener parcial y documentar que el corpus vectorial no prueba el rango de producción.
- [Qlik `Num` devuelve un dual] → no declarar igualdad textual ni numérica hasta comparar el serializador/ejecución real.
- [Los programas que contienen Z2 tienen otros nodos pendientes] → medir el desbloqueo estructural; no atribuir aumento global si el programa sigue sin serializar.

## Ingeniería

- Cambio local a expresiones Qlik, pruebas, catálogo y `PROGRESS.md`; no modifica IR o `.dfw`.
- Sin dependencias nuevas y sin tocar `src/sgm/backend_talend/`.

## Pruebas

- TDD para `Z2.` y rechazo de otros anchos/formatos/argumentos.
- Medición diferencial de los 388 casos y `uv run python tools/ci.py`.

## Migration Plan

No requiere migración; el commit local del hito puede revertirse.
