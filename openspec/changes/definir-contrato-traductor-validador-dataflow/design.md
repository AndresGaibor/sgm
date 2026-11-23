# Diseño

## Decisiones

1. Fijar `contract=sgm.qlik-dataflow.translation` y `contract_version=1.0.0` en un sobre JSON con estado global, nodos, conexiones e issues.
2. Normalizar estados de nodo a `supported`, `partial` o `pending`; no incluir `Operator.component` ni datos de Talend.
3. Conservar `params` como configuración lógica por operación, fuera de las propiedades cerradas del esquema. No presentarlo como payload de Qlik.
4. Derivar `QDF_PENDING_<KIND>` con severity `error` para nodos pendientes y `QDF_PARTIAL_<KIND>` con severity `warning` para candidatos parciales. Mensajes y evidencia acompañan cada issue.
5. Entregar un JSON Schema y un serializador Python usando biblioteca estándar. Si el validador externo no está disponible aquí, registrar la versión como propuesta pendiente de su aceptación, sin decir que el acuerdo ocurrió.

## Fuera de alcance

API/tenant, `.dfw`, conexión al validador remoto, transporte, autenticación y validación semántica ejecutada por Qlik.
