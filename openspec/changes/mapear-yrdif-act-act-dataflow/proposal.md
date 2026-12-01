# Proposal

## Why

El traductor deja `YRDIF(..., 'ACT/ACT')` pendiente porque SAS calcula por separado la fracción de días de años comunes y bisiestos. Los campos calculados de Qlik permiten las operaciones de fecha y calendario necesarias para expresar esa regla sin conectarse al tenant.

## What Changes

- Emitir una expresión candidata para `YRDIF(campo, campo, 'ACT/ACT')` usando fecha serial Qlik, segmentos por año calendario y días bisiestos contados.
- Conservar el orden y signo de fechas invertidas y el nodo en estado parcial.
- Mantener pendientes `AGE`, base omitida/dinámica y argumentos compuestos.
- Añadir pruebas unitarias, serialización `.dfw`, medición diferencial y evidencia oficial SAS/Qlik.

## Capabilities

### New Capabilities

- `qlik-dataflow-mapping`: Historia: como responsable de migración, quiero traducir YRDIF ACT/ACT con campos simples para conservar el cálculo SAS de años comunes y bisiestos.

### Modified Capabilities

Ninguna. Se amplía la capacidad definida en cambios previos que aún no se sincronizan en `openspec/specs/`.

## Impact

Afecta el renderizador de fechas y notas de nodos SAS→Qlik, pruebas de DataFlow, catálogo de equivalencias y `PROGRESS.md`. No cambia el backend Talend, no añade dependencias ni conecta con tenant.

## Historias de usuario

### Historia: YRDIF ACT/ACT

Como responsable de migración, quiero traducir ACT/ACT con campos simples, para calcular los días de cada año con el denominador 365 o 366 que le corresponde.

Criterios de aceptación:
- La fórmula calcula la porción del intervalo en años comunes y bisiestos y respeta el signo al invertir fechas.
- El `.dfw` local contiene Calculate fields con la fórmula emitida.
- Bases y argumentos fuera del subconjunto permanecen pendientes; el nodo traducido queda parcial.
- La medición en los mismos 388 casos no presenta regresiones.
