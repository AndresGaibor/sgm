# Mapeo de extremos de archivo SAS

## ADDED Requirements

### Requirement: Representar lectura y escritura de archivos sin inventar recursos
El traductor DEBE representar `read_file` como `Source` pendiente y `write_file` como `Target` pendiente. DEBE conservar rutas y parámetros SAS en el grafo lógico para revisión, y el `.dfw` local DEBE usar placeholders que no incluyan esas rutas. It MUST NOT serialize file paths into the local `.dfw`.

#### Scenario: Archivo SAS de entrada
- **GIVEN** an IR `read_file` operator
- **WHEN** the graph is mapped and serialized locally
- **THEN** a pending `Source` node is emitted with available SAS parameters, and its file path is absent from the `.dfw`.

#### Scenario: Archivo SAS de salida
- **GIVEN** an IR `write_file` operator
- **WHEN** the graph is mapped and serialized locally
- **THEN** a pending `Target` node is emitted with available SAS parameters, and its file path is absent from the `.dfw`.

### Requirement: Colapsar referencias internas de dataset
Una lectura `read` con una única entrada DEBE representarse mediante una conexión entre los nodos Qlik emitidos más cercanos, sin crear un segundo `Source`. This requirement MUST avoid duplicate source nodes for internal datasets.

#### Scenario: Importación seguida de procesamiento
- **GIVEN** a flow `read_file` → `read` → transformation → `write_file`
- **WHEN** the graph is mapped
- **THEN** the internal `read` is collapsed and edges connect `Source` → transformation → `Target`.
