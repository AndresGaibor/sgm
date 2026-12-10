# Propuesta de conexiones con puertos para el contrato v2

**Estado:** propuesta local para revisión del responsable de `dataflow-local`; todavía no acordada. El adaptador directo a `.dfw` ya conserva puertos para un subconjunto de ramas, pero el contrato v2 de esta propuesta no está implementado.
**Contrato actual:** v1.0.0 permanece sin cambios en [`contrato-validador.md`](contrato-validador.md) y su JSON Schema.

## Motivo

El contrato v1 representa cada conexión con `source`, `target` y `dataset`. Eso identifica los nodos, pero no cuál salida del origen ni cuál entrada del destino usa la arista. Un `Fork` tiene una entrada y varias salidas; sin puerto, dos ramas entre los mismos nodos no se pueden distinguir ni verificar. El serializador `.dfw` local ahora sí resuelve puertos para el subconjunto de `map.branches` del Hito 366. La serialización lógica v1 falla de forma segura cuando el grafo requiere una salida distinta de `DEFAULT`; esta propuesta sigue describiendo el contrato externo que hace falta acordar.

La documentación Qlik indica que `Fork` duplica una entrada en hasta diez salidas. Además, una exportación `.dfw` de `dataflow-local` (`samples/DF_03_TRANSACCIONES.dfw`, revisada en `cebd176`) contiene los tipos de salida `DEFAULT` y `OPTIONAL_1` a `OPTIONAL_9`, asociados a handles UUID. Se conservan los tipos lógicos; los UUID no deben salir al contrato del traductor.

## Propuesta de forma lógica

Crear una versión mayor `2.0.0`. Cada nodo declara puertos lógicos disponibles y cada conexión identifica ambos extremos:

```json
{
  "contract": "sgm.qlik-dataflow.translation",
  "contract_version": "2.0.0",
  "status": "partial",
  "nodes": [
    {"id": "source1", "kind": "Source", "status": "supported", "params": {}, "notes": [], "evidence": [], "ports": {"inputs": [], "outputs": ["out"]}},
    {"id": "fork1", "kind": "Fork", "status": "partial", "params": {}, "notes": [], "evidence": [], "ports": {"inputs": ["in"], "outputs": ["branch_1", "branch_2"]}},
    {"id": "filter1", "kind": "Filter", "status": "partial", "params": {}, "notes": [], "evidence": [], "ports": {"inputs": ["in"], "outputs": ["out"]}},
    {"id": "filter2", "kind": "Filter", "status": "partial", "params": {}, "notes": [], "evidence": [], "ports": {"inputs": ["in"], "outputs": ["out"]}}
  ],
  "connections": [
    {"source": "source1", "source_port": "out", "target": "fork1", "target_port": "in", "dataset": "input"},
    {"source": "fork1", "source_port": "branch_1", "target": "filter1", "target_port": "in", "dataset": "branch_a"},
    {"source": "fork1", "source_port": "branch_2", "target": "filter2", "target_port": "in", "dataset": "branch_b"}
  ],
  "issues": []
}
```

Los nombres `in`, `out` y `branch_N` son identificadores lógicos estables. Un adaptador a `.dfw` los resolvería a los tipos de handle observados y a UUID recién generados para cada documento. En la muestra revisada, `branch_1` puede resolverse a `DEFAULT` y `branch_2` a `OPTIONAL_1`; hay que confirmar esa correspondencia al serializar y validar un flujo de prueba. La tabla de resolución es responsabilidad del adaptador, no del traductor SAS.

Las entradas múltiples —por ejemplo, los lados de un `Join`— también deben tener puertos declarados. Sus nombres y su resolución a handles quedan pendientes hasta contrastar un `.dfw` exportado con ese procesador; no se infieren de `Fork`.

## Reglas para representar ramas SAS

- Crear un `Fork` lógico cuando una misma entrada alimenta dos o más ramas independientes y las condiciones y salidas estén explícitas en la IR.
- Conectar cada salida del `Fork` a la entrada de un filtro de rama. La asociación sigue el orden de ramas de la IR y se registra en `source_port`.
- Mantener `Pending:map` si la condición, el orden de evaluación, la salida por defecto o los efectos de `OUTPUT` no se pueden representar fielmente. No aplanar ramas ni reemplazarlas por `Union`.
- Rechazar más de diez salidas, conforme al límite documentado de `Fork`.
- Validar que cada puerto citado exista en el nodo y que las cardinalidades de entrada y salida sean válidas para su tipo.

## Compatibilidad y criterios de aceptación

El esquema v1 prohíbe propiedades adicionales. Por ello no se deben agregar campos de puerto a un documento `1.0.0`; el serializador v1 y sus consumidores siguen intactos. El consumidor debe aceptar explícitamente el esquema v2 antes de que el traductor emita esa versión.

Antes de implementar v2 se necesita que el responsable del validador confirme:

1. Los campos `ports.inputs`, `ports.outputs`, `source_port` y `target_port`, y que se validen referencias a puertos declarados.
2. La convención lógica `in` / `out` / `branch_N` y si acepta `2.0.0` junto con v1.
3. Un `.dfw` de prueba con `Fork` que confirme el mapeo de ramas a handles y un flujo validado estructuralmente por su herramienta.
4. Un `.dfw` con entrada múltiple, como `Join`, para acordar `target_port` y la resolución de cada lado.

Con esa aceptación, el siguiente cambio será una implementación versionada con esquema v2, serializador y pruebas de referencia para la herramienta validadora. El mapeo directo a `.dfw` local ya cubre condiciones comparativas simples; otras formas ramificadas permanecen pendientes.

## Fuentes revisadas

- Qlik Help, [Fork processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-fork.htm): una entrada, de dos a diez salidas idénticas.
- Exportación local de referencia `dataflow-local/samples/DF_03_TRANSACCIONES.dfw`, commit `cebd176`: tipos de handle de salida de `Fork` y estructura de aristas.
- Contrato actual del traductor: [`translation.schema.json`](../../schemas/qlik-dataflow/translation.schema.json), v1.0.0 estricto.
