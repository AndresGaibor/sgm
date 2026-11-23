# Selección y renombrado DataFlow con esquema conocido

## Objetivo

Ampliar el traductor SAS→DataFlow para resolver `SELECT DROP` y `RENAME` solo cuando la IR aporta un esquema de entrada completo y no ambiguo. El procesador `field-selector` debe conservar las columnas no renombradas, y el catálogo debe reflejar que ya existe salida `.dfw` sintética local.

## Enfoques

1. **Usar únicamente el esquema de salida del operador:** pequeño, pero puede ocultar qué columnas renombra el SAS y no es fuente suficiente para todos los pasos fusionados.
2. **Propagar el esquema inmediato de entrada por una cadena lineal conocida:** elegido. La IR ya expone `Operator.schema`; se aplican solo transformaciones demostrables `rename`, `select keep` y `select drop`. Si un paso cambia el esquema de forma no conocida, las operaciones posteriores dependientes del esquema quedan pendientes.
3. **Usar el esquema global de datasets externos por nombre:** se descarta para este hito porque podría no corresponder a la forma ya transformada del flujo y requiere resolver alias/salidas.

## Límites

- No se infieren columnas ni tipos; se exige nombre simple, único y demostrado.
- `drop` con columna desconocida, salida vacía, nombres ambiguos o falta de esquema permanece pendiente.
- `rename` valida existencia de cada origen y colisiones de destinos, y crea selectores para todas las columnas para preservar las no renombradas.
- El estado sigue parcial hasta validar la semántica del componente en Qlik; emitir `.dfw` local no certifica equivalencia ni importabilidad.
- No se modifica el parser común, la IR compartida con Talend ni el repositorio `dataflow-local`.
