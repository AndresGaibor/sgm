# Contrato del traductor para la herramienta validadora

**Versión propuesta:** `1.0.0`
**Estado:** propuesta para confirmar con el responsable del validador.
**Esquema:** [`translation.schema.json`](../../schemas/qlik-dataflow/translation.schema.json)

Este contrato entrega a la herramienta validadora el grafo lógico producido por el traductor SAS→Qlik DataFlow. Acordamos el intercambio local entre herramientas; no define el formato interno de Qlik, un payload importable ni una llamada al tenant.

## Sobre

- `contract`: identificador fijo `sgm.qlik-dataflow.translation`.
- `contract_version`: versión semántica del formato. Un cambio incompatible requiere nueva versión mayor.
- `status`: `supported`, `partial` o `pending`; resume el estado más incompleto de los nodos.
- `nodes`: procesadores candidatos o `Pending:<operación>`, su estado, parámetros lógicos, notas y evidencia SAS.
- `connections`: aristas con `source`, `target` y etiqueta `dataset` conservada de la IR. Una etiqueta `(interno)` no identifica un recurso Qlik.
- `issues`: pendientes y advertencias por nodo. Cada nota de un nodo parcial produce una advertencia; cada nota de uno pendiente produce un error de traducción.

## Nodo

Cada nodo tiene `id`, `kind`, `status`, `params`, `notes` y `evidence`. Los estados del modelo Python se normalizan a `supported`, `partial` o `pending`. Los `params` son configuración lógica del traductor para revisión; el validador no debe interpretarlos como propiedades serializables de la API Qlik. El `id` solo es estable dentro de una traducción.

La evidencia conserva `file`, `line_start`, `line_end`, `label` y `call`. `label` y `call` pueden ser `null`; las líneas son números de línea inclusivos del origen representado por `file`.

## Pendientes y errores

- `code` es una clave máquina estable por estado y tipo de nodo, por ejemplo `QDF_PENDING_AGGREGATE` o `QDF_PARTIAL_FILTER`.
- `severity=error` significa que el traductor no puede asegurar el mapeo de ese nodo. `severity=warning` significa que emitió un candidato parcial cuya equivalencia necesita revisión.
- `message` es explicativo y puede cambiar entre versiones; el validador debe ramificar por `code`, no por el texto.
- `evidence` repite la evidencia del nodo para que un error pueda mostrarse o exportarse sin resolver referencias adicionales.
- Si el traductor entrega un estado pendiente sin nota, el serializador genera un issue `QDF_PENDING_REASON_MISSING` o `QDF_PARTIAL_REASON_MISSING` con una explicación estructural.

## Compatibilidad y límites

- Las propiedades no declaradas están prohibidas en el sobre, nodo, conexión e issue. `params` queda abierto porque cada operación tiene forma propia.
- El consumidor debe comprobar que `source`, `target` y `node_id` apunten a nodos incluidos. El esquema JSON comprueba tipos y campos, no referencias cruzadas.
- El validador puede verificar consistencia estructural y reglas de aceptación acordadas; la validación semántica de Qlik o la ejecución requieren evidencia y autorización aparte.
- El contrato no transporta credenciales, configuración de tenant ni identificadores de conexión Qlik. No habilita API, creación de recursos, importación de `.dfw` ni ejecución.

## Ejemplo

```json
{
  "contract": "sgm.qlik-dataflow.translation",
  "contract_version": "1.0.0",
  "status": "pending",
  "nodes": [
    {
      "id": "op00003",
      "kind": "Pending:aggregate",
      "status": "pending",
      "params": {"group_by": ["city"], "aggregations": []},
      "notes": ["Falta un esquema de entrada con tipos demostrados en la IR."],
      "evidence": [
        {"file": "program.sas", "line_start": 4, "line_end": 7, "label": null, "call": null}
      ]
    }
  ],
  "connections": [],
  "issues": [
    {
      "code": "QDF_PENDING_AGGREGATE",
      "severity": "error",
      "node_id": "op00003",
      "message": "Falta un esquema de entrada con tipos demostrados en la IR.",
      "evidence": [
        {"file": "program.sas", "line_start": 4, "line_end": 7, "label": null, "call": null}
      ]
    }
  ]
}
```

El responsable de la herramienta validadora debe confirmar este sobre y las convenciones de `code` antes de depender de él. No hay código de esa herramienta en esta rama, por lo que esta versión queda propuesta hasta integrar su aceptación.
