# Salida `.dfw` local desde DataFlowGraph

## ADDED Requirements

### Requirement: Serializar el grafo a estructura `.dfw` local
The translator MUST emitir un documento JSON con `dataflow.graph.nodes` y `dataflow.graph.edges` que pase la validación estructural local de `dataflow-local` para operaciones admitidas.

#### Scenario: Serializar una cadena simple
- **GIVEN** un grafo DataFlow con Source, Select fields y Target
- **WHEN** se serializa como `.dfw` local
- **THEN** el documento contiene nodos y handles con referencias existentes
- **AND** cada arista conecta un handle de salida con uno de entrada
- **AND** serializar dos veces el mismo grafo produce el mismo documento

### Requirement: Señalar referencias sintéticas no importables
The translator MUST marcar como solo local el archivo y las referencias sintéticas de Source y Target.

#### Scenario: Preparar un artefacto local
- **GIVEN** un grafo con nodos Source y Target sin recursos de tenant
- **WHEN** se genera el `.dfw`
- **THEN** la descripción declara que es solo para validación estructural local y no importable
- **AND** los nombres y referencias de destino usan marcadores `LOCAL_ONLY`
- **AND** no se presenta el documento como importable o ejecutable en Qlik Cloud

### Requirement: Rechazar traducciones no representables
The translator MUST rechazar nodos pendientes y configuraciones no soportadas en vez de descartarlos al escribir `.dfw`.

#### Scenario: El grafo contiene un operador pendiente
- **GIVEN** un DataFlowGraph con `Pending:*` o procesador fuera del subconjunto
- **WHEN** se intenta serializar
- **THEN** la operación falla indicando el id y tipo del nodo
- **AND** no se escribe un archivo que silencie el operador

### Requirement: Mantener la validación local fuera del tenant
The translator MUST generar y validar el artefacto sin llamadas de red, credenciales o dependencias de tenant.

#### Scenario: Validar estructura local
- **GIVEN** un `.dfw` sintético generado por el traductor
- **WHEN** se ejecuta el validador local de `dataflow-local`
- **THEN** se comprueba la estructura y configuración requerida del documento
- **AND** el resultado no se interpreta como prueba de equivalencia SAS ni disponibilidad de recursos Qlik
