# Propuesta

## Why

El plan C (C-8) deja dos formas de subconsulta pendientes: la subconsulta en `FROM` y la escalar
correlacionada. La escalar sin correlación ya se calcula en el intérprete (hito 290m). Un defecto
del lowering que quitaba el alias externo dentro de subconsultas se corrigió en el hito 291m. Falta
la subconsulta en `FROM`, que hoy sale como `P-OPERADOR-SIN-SOPORTE` («origen que no es una tabla»).

## What Changes

- `sql_tree` representa el origen de un `FROM` como una consulta anidada, además de una tabla.
- El lowering encadena la consulta anidada como un paso previo, con su propio operador, antes de la
  consulta de fuera.
- El intérprete ejecuta el paso previo y entrega sus filas a la consulta de fuera.
- El emisor de Talend deja la subconsulta en `FROM` como pendiente explícito (no se verifica sin Studio).

## Historias de usuario

**Como** responsable de la migración, **quiero** que una subconsulta en `FROM` se calcule en el
intérprete igual que en SAS, **para** no perder ni inventar filas en las consultas anidadas.

Criterios de aceptación:
- `SELECT s.id FROM (SELECT id, monto FROM WORK.ventas WHERE monto > 15) s` da las filas de `ventas`
  con monto mayor que 15.
- Una subconsulta en `FROM` con alias externo (correlación) queda rechazada, no calculada.
- El emisor no genera un Job para la subconsulta en `FROM` mientras no esté verificada en Studio.

## Capabilities

### New Capabilities
- `subconsulta-from`: subconsulta en `FROM` calculada en el intérprete y pendiente en el emisor.

### Modified Capabilities

## Impact

`src/sgm/ir/sql_tree.py`, `src/sgm/ir/lower_sql_flow.py`, `src/sgm/migrar/interprete.py` (o un módulo
nuevo), `src/sgm/talend_item/` (solo para dejar pendiente). Sin Studio. Frontera con
`src/sgm/backend_talend/`: no se toca.
