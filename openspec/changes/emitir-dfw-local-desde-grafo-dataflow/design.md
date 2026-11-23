# Diseño

`serialize_local_dfw(DataFlowGraph)` adapta el grafo lógico al sobre JSON observado por `dataflow-local`; `write_local_dfw(graph, path)` escribe ese resultado como JSON UTF-8. El contrato lógico `serialize_translation()` permanece separado.

Los IDs de nodos, handles, aristas, fuente y flujo se generan con UUIDv5 deterministas. Las referencias `Source`/`Target` son marcadores `LOCAL_ONLY`; por eso el resultado solo sirve para probar la forma estructural local y no se debe importar a Qlik Cloud.

Se preservan las conexiones del grafo. `Join` y `Union` requieren entradas explícitas y el orden declarado debe coincidir con las aristas. Los nodos `Pending:*`, los procesadores no reconocidos y las configuraciones incompletas fallan con `ValueError`; no se omiten silenciosamente.

La validación local comprueba estructura y campos requeridos del validador, no equivalencia semántica SAS, existencia de recursos ni posibilidad de importación. El código y configuración del repositorio `dataflow-local` se mantienen fuera de este cambio.
