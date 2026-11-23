# Emitir `.dfw` local desde el grafo DataFlow

Añadir un adaptador que escriba un archivo `.dfw` estructural desde `DataFlowGraph` y lo permita validar con `dataflow-local` sin tenant. La salida usa IDs y referencias sintéticas y queda explícitamente marcada como no importable.

## Criterios de aceptación

- La salida contiene el sobre `.dfw`, nodos, handles y aristas verificables localmente.
- Solo se emiten configuraciones conocidas: Source, Target, Select fields, Filter simple, Calculate fields, Join, Union, Sort y Aggregate acotado.
- El adaptador rechaza operaciones pendientes, conexiones inválidas y expresiones o parámetros fuera del subconjunto.
- La salida es determinista, se escribe en UTF-8 y pasa el validador local `dataflow-local`.
- No se conecta al tenant, no genera referencias Qlik importables y no modifica el repositorio externo.
