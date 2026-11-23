# Contrato del grafo lógico para validación

## ADDED Requirements

### Requirement: Serializar una traducción lógica versionada
The translator MUST entregar un sobre JSON versionado con nodos, conexiones y estado global, separado del formato de Qlik y de la entrada `.dfw` del validador externo.

#### Scenario: Traducir un grafo SAS
- **GIVEN** un grafo lógico DataFlow
- **WHEN** se serializa para inspección local o para un futuro adaptador
- **THEN** el sobre contiene identificador y versión del contrato, estado global, nodos y conexiones
- **AND** conserva estado, parámetros, notas y evidencia en nodos, más `source`, `target` y etiqueta `dataset` en conexiones

### Requirement: Publicar pendientes como issues estructurados
The translator MUST incluir issues con código, severidad, nodo, mensaje y evidencia para estados parciales y pendientes.

#### Scenario: Grafo con nodo pendiente
- **GIVEN** un nodo pendiente con nota y evidencia SAS
- **WHEN** se serializa el grafo
- **THEN** genera un issue `QDF_PENDING_<KIND>` de severidad `error` referenciado al nodo y con su evidencia

### Requirement: Mantener el contrato fuera del payload Qlik
The translator MUST declarar los parámetros como representación lógica, no presentarse como una entrada directamente compatible con `dataflow-local` y no realizar llamadas o escrituras al tenant.

#### Scenario: Revisar un contrato sin API
- **GIVEN** el sobre serializado
- **WHEN** se compara con la interfaz actual de `dataflow-local`
- **THEN** se documenta que el validador espera un `.dfw` con `dataflow.graph` y no consume el sobre directamente
- **AND** los issues `QDF_*` se mantienen separados de las violaciones de `validity` del validador
