# Definir el contrato local con el validador DataFlow

Versionar el formato JSON que el traductor SAS→Qlik DataFlow conserva como resultado lógico local: nodos, conexiones, evidencia e issues de traducción parcial o pendiente. La inspección de `dataflow-local` confirma que su interfaz actual recibe archivos `.dfw`, por lo que este sobre no se entrega ni se valida directamente allí. No describe un artefacto Qlik ni un formato de API del tenant.

## Criterios de aceptación

- Un serializador emite un sobre identificado y versionado.
- Los nodos incluyen parámetros lógicos, estado, notas y evidencia; las conexiones conservan origen, destino y etiqueta SAS de dataset.
- Los pendientes generan issues codificados con severidad, nodo, mensaje y evidencia.
- Un JSON Schema revisa la estructura; el contrato documenta que `dataflow-local` recibe `.dfw` y que un adaptador sigue fuera de alcance.
- No se añade llamada de red, configuración de tenant ni dependencia.
