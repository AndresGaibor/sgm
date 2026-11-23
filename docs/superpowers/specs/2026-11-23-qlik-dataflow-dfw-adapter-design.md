# Diseño: adaptador local `DataFlowGraph` a `.dfw`

## Objetivo

Convertir el grafo lógico del traductor a un archivo JSON `.dfw` que `dataflow-local` pueda validar sin tenant. Este primer artefacto es estructural y sintético; debe declarar que no es importable ni ejecutable en Qlik Cloud.

## Alcance y límites

- Conservar nodos, ramas y conexiones en la forma `dataflow.graph.nodes/edges` que espera `dataflow-local`.
- Mapear solo procesadores cuya configuración lógica pueda expresarse en la estructura observada en los `.dfw` de `dataflow-local`.
- Generar IDs deterministas sintéticos para nodos, handles y fuente, además de metadatos mínimos requeridos por el validador local.
- Marcar el `dataflow.description` como artefacto solo para validación estructural local; usar referencias sintéticas para Source/Target.
- Rechazar `Pending:*`, parámetros incompletos y procesadores sin conversión. No borrar pasos para forzar `VALID`.
- Mantener `serialize_translation()` y sus issues `QDF_*` aparte; no añadir red, tenant, credenciales ni dependencias.

## Enfoques considerados

1. **`.dfw` local estructural (elegido):** usa IDs y referencias sintéticos explícitos. Permite ejercitar el serializador y el validador local; no afirma que Qlik pueda importar o ejecutar el archivo.
2. `.dfw` importable desde el primer cambio: requiere referencias reales de conexiones, datasets, espacio, destino y metadatos de tenant que `DataFlowGraph` no contiene. No se puede construir sin inventarlos.
3. Aplazar todo `.dfw`: no permite probar el contrato de la herramienta disponible. Se descarta porque el objetivo de esta entrega es la validación local.

## Contrato de salida

El archivo es JSON UTF-8 con raíz `dataflow`, `sources`, `subflows`, `projections`, `schemas` y `collationLocale`. `dataflow` incluye metadata sintética y `graph` con `nodes` y `edges`. Los nodos siguen las formas observadas: `source/analyticsSource`, `processor/<processor>` y `target/analyticsTarget`, con propiedades `configuration`, handles direccionales y conectores por sus IDs. Las conexiones apuntan a handles existentes. La salida retiene dataset labels como metadatos locales, sin tratarlos como rutas o conexiones Qlik reales.

## Revisión de riesgos

- El validador local revisa estructura, no equivalencia SAS ni disponibilidad de recursos Qlik.
- El formato se infiere de muestras y código de `dataflow-local`; el propietario puede cambiarlo. El adaptador rechazará formas que no pueda representar.
- Los placeholders no se deben subir al tenant. La descripción del archivo lo indicará y los nombres de conexión/destino serán marcadores locales.

## Verificación

Pruebas unitarias de serialización determinista, conexiones/handles válidos, salida no importable explícita y rechazo de operaciones pendientes; suite focal y validación del archivo generado con `python -m emulator.cli validate <archivo.dfw>` en el checkout local, sin `--remote` ni `--apply`.
