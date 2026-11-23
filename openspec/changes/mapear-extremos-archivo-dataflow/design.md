# Diseño

`qlik_dataflow_basic` clasifica `read_file`/`write_file` como candidatos `Source`/`Target` pendientes y copia sus parámetros al modelo lógico. `map_graph` omite un `read` interno con una sola entrada y proyecta las aristas a los nodos Qlik más cercanos, deduplicando los enlaces resultantes.

El serializador `.dfw` mantiene sus placeholders `LOCAL_ONLY`; no serializa las rutas SAS. La semántica, la configuración de conexiones y la importabilidad siguen pendientes.
