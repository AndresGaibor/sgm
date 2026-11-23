# Traducir `AGGREGATE` tipado y acotado a DataFlow

Mapear al candidato Qlik `Aggregate` solo cuando la IR demuestre una entrada, el esquema tipado, las claves de grupo y expresiones `SUM`, `AVG` o `MEAN` sobre columnas numéricas simples. El nodo queda parcial mientras no se validen missing/NULL, precisión, tipo de salida y orden del procesador.

Los casos sin esquema/tipos, claves no demostradas, expresiones compuestas, `COUNT`, otras funciones, agregados escalares sin grupo y remezclas permanecen pendientes con motivo y parámetros SAS conservados.

## Criterios de aceptación

- SUM/AVG/MEAN con clave y campo numérico tipados se traducen con operaciones `Sum`/`Average`.
- La forma resultante conserva tipos de entrada, orden de salida, parámetros SAS, evidencia y una sola arista de entrada.
- Las formas que no satisfacen todas las pruebas quedan `Pending:aggregate` con una razón concreta.
- No se cambia el lowering compartido ni se conecta el traductor al tenant.
