# Definir el contrato local con el validador DataFlow

Versionar el formato JSON que el traductor SAS→Qlik DataFlow entrega a la herramienta validadora: nodos, conexiones, evidencia e issues de traducción parcial o pendiente. El contrato describe un grafo lógico local y no un artefacto Qlik ni un formato de API del tenant.

## Criterios de aceptación

- Un serializador emite un sobre identificado y versionado.
- Los nodos incluyen parámetros lógicos, estado, notas y evidencia; las conexiones conservan origen, destino y etiqueta SAS de dataset.
- Los pendientes generan issues codificados con severidad, nodo, mensaje y evidencia.
- Un JSON Schema revisa la estructura; el contrato declara que falta aceptación de la herramienta si esta no está presente en el repositorio.
- No se añade llamada de red, configuración de tenant ni dependencia.
