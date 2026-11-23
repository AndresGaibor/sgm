# Mapear extremos de archivo a DataFlow local

El traductor representará `read_file` como `Source` y `write_file` como `Target` para que los flujos basados en archivos puedan producir un `.dfw` sintético revisable. Las rutas SAS se conservarán en el grafo lógico, pero el serializador local solo escribirá placeholders.

Las lecturas `read` con una entrada se tratarán como referencias internas y se colapsarán al conectar los nodos emitidos. No se configura ni crea ningún recurso del tenant; la salida continúa siendo `LOCAL_ONLY` y requiere la validación de la herramienta local.
