# Traducir `SELECT DISTINCT` acotado a DataFlow

El traductor emitirá un candidato `Select fields` con `Distinct` cuando PROC SQL seleccione columnas simples, explícitas, únicas y sin alias desde una sola entrada. La operación permanece parcial hasta comprobar la equivalencia de NULL/missing.

`SELECT DISTINCT *`, expresiones, agregaciones y las formas `PROC SORT NODUPKEY`, `NODUPREC` y `DUPOUT=` permanecen pendientes. El traductor no generará ni importará artefactos de tenant.

## Criterios de aceptación

- Un `SELECT DISTINCT id, label` se convierte a selección `keep` de esos campos con `distinct=True`.
- El orden de campos y aristas de entrada se conserva.
- Las formas fuera del subconjunto, incluido `NODUPKEY`, se mantienen pendientes con su IR.
