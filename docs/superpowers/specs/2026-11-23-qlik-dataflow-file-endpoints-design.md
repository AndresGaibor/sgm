# Extender Source y Target a operaciones de archivo

## Objetivo

Traducir `read_file` y `write_file` de la IR a los extremos `Source` y `Target` para que el `.dfw` local represente flujos SAS con archivos. Se conservan los parámetros originales y el estado pendiente de la ubicación real en Qlik.

## Enfoques

1. **Crear componentes Qlik ficticios configurados con la ruta SAS:** se descarta porque una ruta local no identifica una conexión o dataset del tenant.
2. **Mapear solo el tipo lógico Source/Target, con referencias sintéticas y pendiente visible:** elegido. Permite comprobar la estructura del flujo y evita presentar las rutas SAS como recursos Qlik.
3. **Dejar read_file/write_file como operadores desconocidos:** conserva seguridad, pero no permite validar localmente flujos comunes de archivo ni atacar las 701 apariciones detectadas en el corpus.

## Límites

- Las rutas, formatos SAS y nombres de archivos se conservan como parámetros de diagnóstico; no se usan para configurar conexiones reales.
- Los placeholders del `.dfw` siguen marcados `LOCAL_ONLY` y no son importables.
- Ningún nodo Source/Target pasa a soportado hasta contar con recursos Qlik y validación semántica.
- Se separa el mapeo básico del orquestador para mantener los módulos bajo 300 líneas.
