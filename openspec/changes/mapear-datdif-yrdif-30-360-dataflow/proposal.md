# Proposal

## Why

`DATDIF` y `YRDIF` con base literal `30/360` siguen pendientes aunque el intérprete SAS del proyecto ya especifica las reglas para fechas de fin de mes y días 31. Ampliar solo ese subconjunto frecuente puede cubrir dos vectores reproducibles sin asumir equivalencia para bases dinámicas ni argumentos compuestos.

## What Changes

- Traducir las formas `DATDIF(campo, campo, '30/360')` y `YRDIF(campo, campo, '30/360')` a expresiones `Calculate fields` con ajustes SAS de fin de mes y fechas invertidas.
- Mantener los nodos parciales e incluir como límites los tipos/seriales de fecha, missing/NULL y falta de validación en un tenant.
- Mantener pendientes las bases dinámicas, argumentos compuestos y demás bases de `YRDIF` no admitidas.
- Añadir pruebas de traducción y serialización local `.dfw`, documentar evidencia/límites y medir el corpus de 388 casos sin regresiones.

## Capabilities

### New Capabilities

- `qlik-dataflow-mapping`: Historia: como responsable de migración, quiero traducir diferencias SAS con base 30/360 y límites explícitos, para ampliar la cobertura sin inventar semántica.

### Modified Capabilities

Ninguna. La capacidad se viene definiendo en cambios anteriores y todavía no está sincronizada en `openspec/specs/`.

## Impact

Afecta al conversor de expresiones y nodos básicos de `src/sgm/qlik_dataflow_*.py`, pruebas unitarias de DataFlow, catálogo `docs/qlik-dataflow/catalogo-equivalencias-sas-dataflow.md` y `PROGRESS.md`. No cambia el backend Talend, no usa tenant ni agrega dependencias.

## Historias de usuario

### Historia: Diferencias SAS 30/360

Como responsable de migración, quiero traducir DATDIF y YRDIF con base literal 30/360 y campos simples, para representar sus ajustes SAS de calendario en DataFlow.

Criterios de aceptación:
- DATDIF produce días 30/360 con reglas de fin de febrero, días 31 y fechas invertidas.
- YRDIF conserva esas reglas y divide el resultado entre 360.
- Las formas no demostradas continúan como pendientes con evidencia.
- `.dfw` local representa Calculate fields y la cobertura de corpus aumenta sin regresiones.
