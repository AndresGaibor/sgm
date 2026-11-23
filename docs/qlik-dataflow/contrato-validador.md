# Sobre lógico de traducción y compatibilidad con `dataflow-local`

**Versión propuesta:** `1.0.0`
**Estado:** formato lógico local v1; no es compatible directamente con la entrada actual de `dataflow-local`.
**Esquema:** [`translation.schema.json`](../../schemas/qlik-dataflow/translation.schema.json)

La propuesta de una futura versión con puertos para aristas y nodos está en [`contrato-conexiones-puerto-v2-propuesta.md`](contrato-conexiones-puerto-v2-propuesta.md); no forma parte de v1.0.0 ni está implementada.

Se contrastó con el repositorio público [`AndresGaibor/dataflow-local`](https://github.com/AndresGaibor/dataflow-local), rama `main`, en el commit revisado `160c56e1852d96378f4d8007ada0570e3b34f0b2` (2026-11-23). Su comando `dfemu validate` recibe rutas a archivos `.dfw`; para validar localmente requiere `dataflow.graph` (y puede revisar `sources` y `subflows`). No carga este sobre JSON. El traductor aún no genera un `.dfw` importable, así que no existe conexión directa entre ambos proyectos.

Este sobre conserva el grafo lógico producido por el traductor SAS→Qlik DataFlow para inspección. No es la entrada de `dataflow-local` ni define el formato interno de Qlik, un payload importable o una llamada al tenant. Desde el Hito 309 hay un adaptador separado que recibe `DataFlowGraph` y genera `.dfw` sintético para validación estructural local.

## Sobre

- `contract`: identificador fijo `sgm.qlik-dataflow.translation`.
- `contract_version`: versión semántica del formato. Un cambio incompatible requiere nueva versión mayor.
- `status`: `supported`, `partial` o `pending`; resume el estado más incompleto de los nodos.
- `nodes`: procesadores candidatos o `Pending:<operación>`, su estado, parámetros lógicos, notas y evidencia SAS.
- `connections`: aristas con `source`, `target` y etiqueta `dataset` conservada de la IR. Una etiqueta `(interno)` no identifica un recurso Qlik.
- `issues`: diagnósticos del traductor, no errores del validador. Cada nota de un nodo parcial produce una advertencia; cada nota de uno pendiente produce un error de traducción.

## Nodo

Cada nodo tiene `id`, `kind`, `status`, `params`, `notes` y `evidence`. Los estados del modelo Python se normalizan a `supported`, `partial` o `pending`. Los `params` son configuración lógica del traductor para revisión; el validador no debe interpretarlos como propiedades serializables de la API Qlik. El `id` solo es estable dentro de una traducción.

La evidencia conserva `file`, `line_start`, `line_end`, `label` y `call`. `label` y `call` pueden ser `null`; las líneas son números de línea inclusivos del origen representado por `file`.

## Pendientes y errores

- `code` es una clave máquina estable del traductor por estado y tipo de nodo, por ejemplo `QDF_PENDING_AGGREGATE` o `QDF_PARTIAL_FILTER`. No es un código de Qlik ni de `dataflow-local`.
- `severity=error` significa que el traductor no puede asegurar el mapeo de ese nodo. `severity=warning` significa que emitió un candidato parcial cuya equivalencia necesita revisión.
- `message` es explicativo y puede cambiar entre versiones; el validador debe ramificar por `code`, no por el texto.
- `evidence` repite la evidencia del nodo para que un error pueda mostrarse o exportarse sin resolver referencias adicionales.
- Si el traductor entrega un estado pendiente sin nota, el serializador genera un issue `QDF_PENDING_REASON_MISSING` o `QDF_PARTIAL_REASON_MISSING` con una explicación estructural.

## Compatibilidad y límites

- Las propiedades no declaradas están prohibidas en el sobre, nodo, conexión e issue. `params` queda abierto porque cada operación tiene forma propia.
- El consumidor debe comprobar que `source`, `target` y `node_id` apunten a nodos incluidos. El esquema JSON comprueba tipos y campos, no referencias cruzadas.
- La validación local de `dataflow-local` llama `dfw.validate()` sobre el documento `.dfw` y devuelve una lista de mensajes; su CLI imprime `OK`/`FAIL` y termina con código 0/1.
- La validación remota de `dataflow-local` envía `dataflow.graph` al tenant y recibe `validity`, con `status` (`VALID`, `INVALID` o `REJECTED`), posibles `nodesConstraintViolations` (`code` y `title`) y, ante rechazo HTTP estructural, la etiqueta `DATAFLOW_STRUCTURAL_ERROR`. Estos diagnósticos tienen otro productor y otra semántica que los issues `QDF_*`.
- No se puede mapear de forma fiable un issue `QDF_*` a una violación Qlik: el primero describe una limitación de traducción SAS; el segundo valida un grafo DataFlow `.dfw`. El adaptador local desde `DataFlowGraph` mantiene separados ambos resultados; sus referencias sintéticas no equivalen a recursos reales.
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

El dueño de `dataflow-local` debe acordar una interfaz para intercambiar este sobre lógico antes de depender de ese formato. El adaptador `.dfw` estructural no consume ni modifica el sobre v1, y no conecta automáticamente ambos repositorios. Los códigos `QDF_*` permanecen locales al traductor.

## Archivo `.dfw` estructural local

`sgm.qlik_dataflow_dfw.serialize_local_dfw()` adapta `DataFlowGraph` a la estructura `.dfw` que acepta el validador local; `write_local_dfw()` escribe JSON UTF-8. Es una salida separada del contrato lógico descrito arriba.

El archivo usa IDs deterministas y referencias `LOCAL_ONLY` para `Source` y `Target`. Su descripción indica `SOLO VALIDACION ESTRUCTURAL LOCAL; NO IMPORTABLE`. No se debe importar a Qlik Cloud ni usar como configuración real de conexión, dataset o destino.

El adaptador emite `Select fields` con lista `keep` explícita, `Filter` de una comparación simple entre campo y literal, `Calculate fields`, `Join` equijoin, `Union`, `Sort` y `Aggregate` cuando sus parámetros ya están explícitos. Rechaza `Pending:*`, rename aislado sin esquema (porque no se puede asegurar que conserve los otros campos), filtros fuera del patrón y parámetros incompletos. No elimina operaciones para obtener un archivo validable.

La validación local de `dataflow-local` comprueba estructura y claves obligatorias observadas. No comprueba equivalencia semántica SAS, tipos/colación/missing, existencia de conexiones ni importabilidad; esos puntos requieren evidencia y una validación posterior en Qlik. La validación se realiza localmente, sin opciones remotas ni credenciales.
