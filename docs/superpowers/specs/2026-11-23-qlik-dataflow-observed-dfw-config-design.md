# Alinear configuraciones DataFlow con exportaciones observadas

## Objetivo

Emitir la forma de configuración de los procesadores que ya traduce el adaptador según las estructuras encontradas en los `.dfw` compartidos por el usuario. El emisor seguirá siendo local y sus nodos seguirán parciales.

## Enfoque

Usar las claves y tipos observados en las exportaciones para `field-selector`, `field-remover`, `filter`, `calculate-fields`, `join`, `union`, `sort` y `aggregate`. Convertir solo parámetros que el grafo lógico ya demuestra; `DROP` sin esquema genera un candidato parcial `Remove fields` con nombres simples únicos y advierte que la existencia en la fuente no está demostrada. Probar las formas con aserciones portables de configuración y con el validador local `dataflow-local`.

## Límites

- No se copian archivos `.dfw` al repositorio ni se reutilizan identificadores, conexiones, etiquetas o datos del usuario.
- No se declara equivalencia semántica SAS/Qlik, importabilidad ni ejecución en tenant.
- `DROP` que deja la tabla sin columnas o usa nombres inválidos/duplicados se mantiene pendiente.
- Source/Target continúan con placeholders `LOCAL_ONLY`.
- La aceptación del emulador local por sí sola no demuestra que la forma interna coincida con un export real.
