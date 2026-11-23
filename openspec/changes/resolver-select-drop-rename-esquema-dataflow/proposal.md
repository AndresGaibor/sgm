# Resolver SELECT DROP y RENAME con esquema demostrado

Ampliar el traductor para convertir `SELECT DROP` y `RENAME` a `Select fields` cuando la IR demuestra el esquema completo de entrada. La conversión debe conservar columnas, orden conocido y pendientes ante esquemas incompletos o conflictos.

## Criterios de aceptación

- `drop` enumera como selección positiva todos los campos restantes del esquema conocido.
- `rename` genera selectores para todos los campos y cambia solo los nombres indicados.
- Las cadenas lineales `map.steps` propagan nombres tras `select` y `rename` conocidos.
- Falta de esquema, campos inexistentes, ambigüedad o colisión produce un nodo pendiente.
- Los `.dfw` locales generados pasan `dataflow-local` y siguen marcados no importables.
