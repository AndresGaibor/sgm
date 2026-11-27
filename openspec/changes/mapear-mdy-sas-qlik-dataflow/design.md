# Design

## Context

El reconocedor central de expresiones ya traduce expresiones escalares a Qlik y `_derive_nodes` conserva la asignación fuente y marca los candidatos como parciales. El serial `21916` se usa en el adaptador para el desplazamiento de fecha SAS/Qlik.

## Goals / Non-Goals

**Goals:** añadir un patrón regex cerrado de `MDY` y notas específicas de límites; comprobar los casos desbloqueados del corpus.

**Non-Goals:** resolver año de dos cifras (`YEARCUTOFF`), inferir tipos/rangos de campos, normalizar entradas inválidas ni conectar con Qlik.

## Decisions

- Reordenar argumentos en Qlik como año, mes, día y restar el serial offset SAS/Qlik (`21916`). SAS documenta `MDY(month, day, year)`; Qlik documenta `MakeDate(YYYY, MM, DD)` y ambos valores resultan en fecha serial.
- Aceptar solo campos simples para mes/día y año literal decimal de 1000 a 9999; expresiones más generales no tienen evidencia suficiente para esta entrega.
- Reusar el estado parcial común y agregar notas de validación para tipos, missing/NULL, rangos calendario y ejecución Qlik.
- Alternativa descartada: emitir `MakeDate` para cualquier combinación de argumentos, porque los años cortos dependen de `YEARCUTOFF` y el valor/rango de expresiones dinámicas no está demostrado.

## Risks / Trade-offs

- [Diferencia en valores faltantes o fechas inválidas] → mantener el nodo parcial y dejar la diferencia claramente anotada hasta una batería en DataFlow real.
- [Los nombres simples no prueban tipos ni existencia de columnas] → conservar la nota de esquema y no elevar el estado semántico.

## Ingeniería

- El cambio queda en el adaptador Qlik, pruebas, catálogo y `PROGRESS.md`; no altera IR ni `.dfw`.
- Sin dependencias nuevas. La frontera con `src/sgm/backend_talend/` permanece intacta.

## Pruebas

- Prueba focal de expresiones y asignación fuente, casos fuera del subconjunto y serialización local.
- Comparación antes/después sobre los 388 casos y ejecución de `uv run python tools/ci.py` para verificar regresiones.

## Migration Plan

No requiere migración. El rollback consiste en revertir el commit local del hito.
