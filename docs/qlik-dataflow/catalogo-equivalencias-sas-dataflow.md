# Catálogo inicial de equivalencias SAS a Qlik DataFlow

**Revisión:** 2026-11-23
**Alcance:** nodos actuales `read`, `filter`, `aggregate`, `write` y operaciones priorizadas `select`, `rename`, `derive`, `join`, `union`, `sort`, `dedup`.

Este catálogo guía el traductor desde la IR SAS hacia componentes de **Qlik Cloud Analytics DataFlow**. Un componente documentado como candidato no significa que el traductor ya lo emita ni que el resultado se pueda importar o ejecutar. La integración con el tenant y su validación pertenecen a otra herramienta. No se usa documentación de Qlik Talend Data Integration como prueba de comportamiento de Analytics DataFlow.

## Estados

- **Soportada:** forma SAS, componente DataFlow, configuración y semántica están demostrados; hay prueba del traductor para el caso.
- **Parcial:** existe un componente candidato y una parte de la semántica coincide, pero hay diferencias de expresiones, esquema, valores faltantes, orden u otros casos todavía no cubiertos.
- **Pendiente:** falta evidencia suficiente o no hay una configuración DataFlow equivalente demostrada. El traductor debe conservar la operación y su evidencia sin inventar componente ni parámetros.

Los estados califican la traducción semántica. Existe un sobre lógico local versionado ([contrato](contrato-validador.md), [JSON Schema](../../schemas/qlik-dataflow/translation.schema.json)) y un adaptador que emite `.dfw` sintéticos para validación estructural local. Ninguna fila certifica un artefacto importable o ejecutable: los recursos Source/Target son `LOCAL_ONLY`, y la equivalencia de componentes aún no se ha comprobado en un tenant.

## Matriz

| Operación IR SAS | Componente DataFlow candidato | Parámetros SAS de la IR que deben traducirse | Parámetros/configuración DataFlow documentados | Estado inicial |
|---|---|---|---|---|
| `read_file` | `Source` | `datafile`, `outputs`, formato y opciones detectadas | Fuente, conexión, ubicación y esquema | **Pendiente:** el adaptador conserva la ruta SAS en el grafo lógico para revisión, pero no la copia al `.dfw`; la salida local usa un placeholder y requiere configurar el recurso real. |
| `read` | `Source` si es lectura externa; nodo interno se colapsa | `dataset`; a veces `in` | Flujo entre procesadores o fuente configurada | **Pendiente:** las lecturas internas se omiten para evitar duplicar el Source ya creado por `read_file`; una fuente SAS sin recurso Qlik configurado no es ejecutable. |
| `filter` | `Filter` | `expression`; opcionalmente `outputs` | Campo, operador, comparación con valor o campo, combinación de filtros | **Parcial:** la IR conserva una expresión SAS general; DataFlow configura predicados por campo. Hay que traducir operadores, funciones y semántica de missing/null antes de declararla equivalente. |
| `select` | `Select fields` (`keep` y `drop` con esquema) o `Remove fields` (`drop` explícito sin esquema) | `mode` (`keep`/`drop`), `names` | Campos seleccionados o campos que se deben eliminar, y opción `Distinct` | **Parcial:** `keep` convierte nombres explícitos; con esquema completo `drop` conserva la lista positiva. Sin esquema, `drop` genera `Remove fields` para nombres simples y únicos; la existencia de los campos y que queden columnas de salida no están demostradas. `Distinct` no se activa por inferencia. |
| `rename` | `Select fields` | `pairs` (campo origen, campo destino) | Renombrado y orden de los campos | **Parcial:** se resuelve con esquema completo; los selectores enumeran también las columnas no renombradas. Sin esquema, origen ausente o colisión de destino, queda pendiente. |
| `derive` | `Calculate fields` | `assignments` (`target`, `expression`), opcionalmente `declared`, `outputs`, `modo`, `estado` | Nombre del campo y expresión Qlik Script por cada campo calculado | **Parcial:** acepta copias, `+`, `-`, `*` sobre identificadores/enteros y `UPCASE`, `LOWCASE`, `STRIP` de un identificador, emitidos como `Upper`, `Lower`, `Trim`. Funciones anidadas, opciones, formatos e informats siguen pendientes. Falta validar alfabeto/colación, tipos, colisiones y valores missing en DataFlow. |
| `join` | `Join` | `join_type`, `keys`, `sources`, `condition`; DATA step `MERGE` también puede aportar `by`, `in_flags`, `modo` | Dos entradas, tipo inner/left/right/full y pares de campos llave | **Parcial:** el adaptador convierte dos entradas con una o más llaves simples de igualdad y tipo inner/left/right/full. `cross`, predicados arbitrarios y DATA step `MERGE` quedan pendientes. SAS PROC SQL hace coincidir missing con missing; falta confirmar cómo el procesador Qlik compara llaves NULL. También falta validar colisiones/nombres de salida. |
| `union` | `Union` | `sources`; ramas SQL aportan `all`, `columns_by_branch`, `outer_union_corr`, `outputs` | Varias entradas y opción para conservar o quitar duplicados | **Parcial:** el adaptador emite `UNION`/`UNION ALL` solo si cada rama declara nombres simples, únicos e idénticos en el mismo orden. Así la alineación por nombre de Qlik coincide con la posición SAS. `SELECT *`, proyecciones desalineadas, `OUTER UNION CORR`, `EXCEPT`, `INTERSECT` y `SET` de DATA step quedan pendientes; los tipos y la eliminación de duplicados deben validarse en Qlik. |
| `sort` | `Sort` | `by`, `descending`, `inputs`, `equals`, `outputs` | Un flujo de entrada; campo y orden ascendente/descendente por clave | **Parcial:** el adaptador emite el candidato con una entrada y claves simples únicas con direcciones correspondientes, usando ascendente cuando SAS omite `DESCENDING`. `BY _ALL_`, claves no simples y entradas no unitarias quedan pendientes. No se declaran equivalentes la colación, posición de missing ni estabilidad de empates (`EQUALS/NOEQUALS`). |
| `dedup` | `Select fields` con `Distinct`, para `SELECT DISTINCT` explícito | `by`, `keep`, `outputs`, `duplicate_outputs`; SQL aporta `sql_distinct_projection` | Campos seleccionados y opción `Distinct` | **Parcial:** solo se mapea `SELECT DISTINCT` de columnas simples, explícitas, únicas, sin alias, sobre una entrada. `SELECT DISTINCT *`, expresiones, alias, agregados y `NODUPKEY`, `NODUPREC` o `DUPOUT=` quedan pendientes. Falta validar la comparación de NULL/missing. |
| `aggregate` | `Aggregate` | `group_by`, `aggregations` (`expression`, `alias`), `outputs`, `pendiente`, `group_outputs`, `output_order`; la IR de entrada aporta `schema` tipado | Una entrada, campos de agrupación, campo agregado, operación y nombre de salida | **Parcial:** mapea `SUM`, `AVG` y `MEAN` sobre campos simples solo si la entrada tiene esquema con tipos demostrados, las claves son simples/tipadas, cada agregado es numérico y la proyección tiene el orden grupo→agregados. Scalar sin grupo, `COUNT`, `MIN/MAX`, expresiones compuestas, remezcla, nombres/order fuera del subconjunto y tipos ausentes quedan pendientes. Missing/NULL, precisión y tipos de salida no están validados. |
| `write_file` | `Target` | `outfile`, `inputs`, formato y opciones detectadas | Destino, conexión, espacio, ubicación y formato | **Pendiente:** la ruta SAS se conserva solo en el grafo lógico; el `.dfw` local usa un placeholder, sin elegir ni crear un destino Qlik. |
| `write` | `Target` | `dataset` | Flujo a un destino configurado | **Pendiente:** el nombre de dataset SAS no basta para elegir conexión, espacio, ruta ni formato Qlik. |

En el adaptador actual, `select`/`rename` de nodos directos y cadenas lineales `map.steps` se exponen como `Select fields`. Con esquema completo y nombres únicos, `select drop` se convierte a una selección positiva de las columnas restantes y `rename` enumera todos los campos, aplicando las salidas renombradas sin perder los demás. La propagación se invalida después de un paso que pueda cambiar el esquema de forma no demostrada. Sin esquema, nombres inexistentes, ambigüedad o colisiones, la operación queda pendiente. `derive` emite un `Calculate fields` por asignación para preservar referencias secuenciales. Acepta copias de campo y expresiones de una operación binaria `+`, `-` o `*` sobre identificadores simples/enteros. División, decimales, paréntesis, exponentes, funciones, autoasignaciones y asignaciones con atributos/estado quedan pendientes. El SAS produce missing cuando un operando aritmético falta; Qlik propaga NULL, pero el esquema y la representación del missing en la entrada Qlik no están demostrados, así que las derivaciones numéricas quedan parciales. Un `join` se convierte solo si es la primera operación de un flujo lineal con exactamente dos entradas, llaves simples explícitas y un tipo admitido. El adaptador conserva el orden de entrada y deja pendiente la equivalencia de missing en llaves y el esquema de salida. Un `UNION` SQL se convierte solo si todas las ramas declaran los mismos nombres únicos en el mismo orden; esa condición evita que la alineación por nombre de Qlik cambie la alineación posicional SAS. Se conserva la opción de duplicados y el orden de ramas. La equivalencia de tipos, NULL y deduplicación aún debe validarse. Las operaciones parciales conservan la IR de origen y no son un payload serializable de Qlik.

## Límites del traductor que afectan el catálogo

1. La IR final de compilación puede contener un nodo `map` con una lista ordenada de suboperaciones (`filter`, `derive`, `rename`, `select`, `join`). El adaptador debe inspeccionar tanto nodos directos como esos pasos internos; no debe marcar el `map` completo como una operación Qlik desconocida ni perder el orden. Las asignaciones `derive` secuenciales se emiten en procesadores separados.
2. El mapeo debe usar `Operator.kind`, `Operator.params`, `Operator.schema` y `Evidence`; no debe depender de `Operator.component` ni de estados de Talend.
3. Si falta un tipo o nombre de campo, el resultado debe quedar parcial o pendiente con la razón y la evidencia disponibles. Los esquemas externos se leen de `env/schemas.json` y los tipos derivados solo se aceptan si el SAS los demuestra; no se consultan bases.
4. Los estados del catálogo son punto de partida. Una fila pasa a **Soportada** solo después de pruebas de semántica y de que la frontera de salida del traductor esté acordada con la herramienta validadora del tenant.
5. La documentación de construcción y exportación de DataFlows describe el flujo de trabajo del producto, pero no define el contrato para crear programáticamente un grafo importable. El `.dfw` sintético actual solo habilita validación estructural local; la salida importable sigue **NO-GO** hasta verificar un contrato oficial.
6. `read_file` y `write_file` solo habilitan extremos estructurales con placeholders locales. La ubicación SAS nunca se convierte automáticamente en un recurso del tenant ni se incluye en el `.dfw` sintético.

## Evidencia de Qlik

Solo se citan páginas de Qlik Cloud Analytics DataFlow, no de Qlik Talend Data Integration.

| Componente | Evidencia oficial |
|---|---|
| Fuentes, procesadores y destinos | [Building a data flow](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/Creating-data-flow.htm) |
| Filter | [Filter processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-filter.htm) |
| Select y rename | [Select fields processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-select-columns.htm) |
| Eliminar campos | [Remove fields processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-remove-columns.htm) |
| Derivaciones | [Calculate fields processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-calculate-fields.htm) |
| Funciones de texto Upper, Lower y Trim | [Qlik string functions](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/StringFunctions/string-functions.htm) |
| Operadores aritméticos de script | [Numeric operators](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/Operators/NumericOperators.htm) |
| Propagación de NULL en script | [NULL value handling](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/null-value-handling.htm) |
| Join | [Join processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-join.htm) |
| Union | [Union processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-union.htm) |
| Aggregate | [Aggregate processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-aggregate.htm) |
| Sort | [Sort processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-sort.htm) |
| Deduplicación de filas proyectadas | [Select fields processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-select-columns.htm) |
| Exportación/traslado de DataFlows | [Managing data flows](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/managing-data-flows.htm) |
| Tipos de fuente, esquema y CSV | [Building a data flow](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/Creating-data-flow.htm) |
| NULL de acuerdo con la entrada | [NULL value handling](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/null-value-handling.htm) |

### Forma observada en exportaciones `.dfw` compartidas

Se revisaron en modo lectura los 16 archivos `.dfw` proporcionados. El validador local `dataflow-local` aceptó 13; los otros 3 contienen handles `DEFAULT` sin conexión (9 incidencias en total). Entre los ejemplos aparecen 23 tipos distintos de componentes. Estas observaciones describen exportaciones concretas; no sustituyen una especificación oficial ni demuestran importabilidad de archivos generados.

Las configuraciones de procesador observadas usan estas formas: `filter.filters` contiene `columnName`, `function`, `operator`, `compareWith`, `value` y `columnToCompareWith`; `calculateFields` contiene `newColumnName`, `expressionStatement`, `anchorColumn`, `rightOfAnchor` y `fieldReferences`; `join.conditions` usa `leftKey`, `rightKey` y `keepBothKeysInOutput`; `sort.sortFields` usa `fieldPath` y `sortOrder`; `aggregate.groupBy` contiene objetos `fieldPath` y sus operaciones usan `operation`, `fieldPaths` y `outputFieldPath`; y `field-remover.selectors` usa `$path_name`, `path` y `selected`. Los procesadores observados también incluyen `$state: CONFIGURED`.

El serializador local se alineó con esas claves para los componentes que ya emite. En la medición actual del corpus, los 20 `.dfw` localmente aceptados contienen 17 configuraciones de procesador de los tipos presentes en los ejemplos, y las 17 coinciden con esas formas. Source/Target siguen con placeholders `LOCAL_ONLY`; la cifra no mide equivalencia semántica ni ejecución en Qlik.

Qlik documenta que `Select fields` devuelve valores distintos mientras selecciona campos. SAS PROC SQL especifica que `SELECT DISTINCT` produce una fila por cada combinación seleccionada y elimina filas si coinciden los valores de todas las columnas seleccionadas. El adaptador mapea solo una proyección explícita de columnas simples, únicas y sin alias. El resultado es parcial hasta validar en Qlik cómo compara NULL con los valores missing SAS. Este caso no cubre `NODUPKEY`, que deduplica por las claves de `BY` y retiene una observación, ni `NODUPREC` o `DUPOUT=`; esas formas siguen pendientes.

### Missing y NULL dependen de la fuente

DataFlow admite datasets cargados desde distintos formatos y tablas de conexiones; el esquema de un dataset se puede revisar y actualizar al configurar la fuente. La guía de Qlik indica que valores NULL de ODBC se reconocen como NULL, mientras que los archivos de texto no contienen NULL por definición y requieren configurar `NULLINTERPRET` para interpretar un símbolo como NULL. Por tanto, la expresión aritmética Qlik puede propagar NULL, pero el traductor no puede asumir que un missing numérico SAS llegará como NULL sin conocer el conector, el formato y su configuración. Los esquemas SAS locales describen columnas/tipos SAS y no prueban esa transformación de entrada en Qlik.

## Evidencia SAS y huella de la IR

| Semántica SAS | Referencia local por página | Constructor/forma de IR |
|---|---|---|
| Selección SQL y cláusulas | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), `SELECT` p. 37; [texto](../referencia/sas/sqlproc.txt) | `select`: `mode`, `names`; `src/sgm/ir/operadores.py`, `proyectar` |
| Asignación DATA step | [SAS LESTMTSREF, índice](../referencia/sas/lestmtsref.INDEX.md), p. 44; [texto](../referencia/sas/lestmtsref.txt) | `derive`: `assignments`; `operadores.py`, `calcular` |
| Conversión de mayúsculas/minúsculas y recorte de blancos | [SAS LEFUNCTIONSREF, índice](../referencia/sas/lefunctionsref.INDEX.md), `LOWCASE` p. 1219, `STRIP` p. 1548, `UPCASE` p. 1618; [texto](../referencia/sas/lefunctionsref.txt) | Subconjunto unario de un único campo simple; otras opciones/expresiones se conservan pendientes |
| Operadores y missing en aritmética | [SAS LRCON, índice](../referencia/sas/lrcon.INDEX.md), operadores pp. 143–144 y propagación de missing p. 128; [texto](../referencia/sas/lrcon.txt) | `derive`: solo traduce subconjuntos sintácticos explícitos |
| Renombrado de variables | [SAS LEDSOPTSREF, índice](../referencia/sas/ledsoptsref.INDEX.md), `RENAME=` p. 82; [texto](../referencia/sas/ledsoptsref.txt) | `rename`: `pairs`; `operadores.py`, `renombrar` |
| Join y predicados de join | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), joins pp. 96–101; [texto](../referencia/sas/sqlproc.txt) | `join`: `join_type`, `keys`, `sources`, `condition`; `operadores.py`, `unir` y `combinar` |
| Coincidencia de missing en joins SQL | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), NULL/missing en joins p. 102; [texto](../referencia/sas/sqlproc.txt) | PROC SQL hace coincidir missing del mismo tipo en las llaves |
| Filas duplicadas de `SELECT DISTINCT` | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), eliminación de filas duplicadas pp. 42–43; [texto](../referencia/sas/sqlproc.txt) | La fila se considera repetida cuando coinciden todas las columnas seleccionadas; `SELECT DISTINCT *` considera todas las columnas |
| Set operators, UNION y OUTER UNION | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), columnas por posición y tipos p. 129, `UNION` p. 131, `ALL` p. 132, `OUTER UNION` p. 135; [texto](../referencia/sas/sqlproc.txt) | `union`: `sources`, `all`, `outer_union_corr`, `columns_by_branch`; `operadores.py`, `concatenar` y `ramas_union` |
| Orden de resultados SQL | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), `ORDER BY` pp. 37–38; [texto](../referencia/sas/sqlproc.txt) | `sort`: `by`, `descending`; `sql_tree.py`, `order_by` |
| Ordenamiento y `DESCENDING` | [SAS PROC, índice](../referencia/sas/proc.INDEX.md), `PROC SORT` p. 2460, orden numérico/caracteres p. 2453, ejemplo `DESCENDING` p. 2489 y empates `EQUALS/NOEQUALS` p. 2491; [texto](../referencia/sas/proc.txt) | `sort`: `by`, `descending`, `inputs`, `equals`; `operadores.py`, `ordenar` |
| `NODUPKEY` y observación retenida | [SAS PROC, índice](../referencia/sas/proc.INDEX.md), `NODUPKEY` p. 1626 y ejemplo p. 2502; [texto](../referencia/sas/proc.txt) | `dedup`: `by`, `keep`, `outputs`, `duplicate_outputs`; permanece pendiente por la fila retenida y la semántica de sort |
| Funciones agregadas y tipos de resultado | [SAS SQLPROC, índice](../referencia/sas/sqlproc.INDEX.md), lista de funciones p. 76, agregados en SQL pp. 78–82; [texto](../referencia/sas/sqlproc.txt) | SAS define `AVG`/`MEAN` como promedio, `SUM` como suma y `COUNT` como cuenta de valores no missing; la IR lleva texto de expresión, grupos, nombres y orden, pero el tipo de cada campo procede del esquema de entrada |

El `sort` del adaptador se traduce si demuestra una sola entrada y claves identificadoras distintas, con un orden ascendente/descendente por clave. Para `PROC SORT`, la lista `inputs` identifica esa entrada; para `ORDER BY`, se conserva la arista de la IR. El estado es parcial porque faltan validar colación, orden de missing y estabilidad de empates.

Los parámetros anteriores reflejan constructores de la IR, no un contrato de API de Qlik. Las páginas citadas y la descripción de `OPERATOR_KINDS` están en `src/sgm/ir/operadores.py` y `src/sgm/ir/models.py`; la fusión de pasos en `map` ocurre en `src/sgm/passes/p06_flow_fusion.py`.

## Siguiente trabajo técnico

1. Validar en una fuente DataFlow conocida que los missing SAS de entrada se representen como NULL Qlik y comprobar tipos/precisión antes de ampliar operadores o declarar soportado el subconjunto aritmético.
2. Verificar en Qlik la comparación de NULL en llaves, columnas homónimas de `join`, tipos correspondientes y deduplicación de `union`.
3. Validar en Qlik el orden numérico/textual, missing y empates de `Sort` frente a SAS antes de ampliar el mapeo.
4. Validar en DataFlow la comparación de NULL/missing y precisión para `SELECT DISTINCT` y `Aggregate`; mantener pendientes `COUNT`, agregados compuestos, escalares y las formas `NODUPKEY`, `NODUPREC`, `DUPOUT=` hasta demostrar sus semánticas.
5. Confirmar con el responsable del validador la versión 1.0.0 del contrato local y ajustar consumidores antes de usarlo como interfaz acordada; esto no habilita a crear recursos ni a llamar la API del tenant desde este traductor.
