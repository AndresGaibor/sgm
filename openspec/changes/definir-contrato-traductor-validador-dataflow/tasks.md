# Tareas

## Pruebas
- [x] Primero añadir pruebas que fallen al serializar un grafo real a nodos, conexiones, evidencia e issues.
- [x] Comprobar que el sobre serializado pueda codificarse a JSON y que el esquema documente los campos requeridos.

## Implementación
- [x] Crear serializador versionado, estados de contrato y códigos de issues.
- [x] Añadir JSON Schema estricto para el sobre, nodos, conexiones, evidencia e issues.
- [x] Documentar semántica y límites, incluida la aceptación pendiente del consumidor externo.

## Cierre
- [x] Validar OpenSpec, suite, Ruff y CI; registrar Hito 307 y crear commit local.
- [ ] Acordar con el responsable de `dataflow-local` una futura interfaz/adaptador `.dfw`; no tratar el sobre lógico ni los códigos `QDF_*` como contrato de entrada/salida del validador hasta entonces.
