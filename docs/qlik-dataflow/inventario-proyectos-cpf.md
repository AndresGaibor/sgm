# Inventario de proyectos SAS en formato CPF

## Qué se revisó

Se inspeccionaron las estructuras ZIP de `Proyectos_1.zip`, `Proyectos_2.zip` y
`Proyectos_3.zip` sin extraer ni publicar sus contenidos. En conjunto contienen 4.828 entradas
`.cpf` y no traen archivos `.sas` sueltos. La suma declarada de tamaños descomprimidos es de
aproximadamente 1,23 GB. El CPF representa un flujo de proyecto con nodos, puertos y conectores;
algunos nodos guardan código SAS dentro de sus parámetros.

Se tomó una muestra estratificada de 300 archivos (100 por ZIP). En 299 se observaron parámetros
`code`; la muestra contenía unos 12.009 bloques de código. Estas cifras describen la muestra, no
una auditoría completa ni el porcentaje traducible del inventario. El conteo de patrones puede
solaparse y no prueba que el bloque compile o tenga semántica conocida.

## Frecuencia observada en la muestra

| Forma observada | Proyectos de la muestra |
| --- | ---: |
| `PROC SQL` | 99,7% |
| `JOIN` SQL | 88,7% |
| Macros | 87,7% |
| DATA step | 77,0% |
| `PROC IMPORT` / `PROC EXPORT` | 75,7% |
| `COMPRESS` | 51,3% |
| `SCAN` | 47,3% |
| `PROC TRANSPOSE` | 37,0% |
| `INPUT` | 36,7% |

Son porcentajes de proyectos muestreados con al menos una coincidencia textual; las formas pueden
aparecer en comentarios o macros, y un programa puede tener varias. No equivalen a cobertura del
traductor. `PROC TRANSPOSE` requiere análisis propio de BY, ID, variables transpuestas, nombres,
tipos y missing antes de mapearse a `Unpivot` u otro componente.

## Lector CPF incorporado

`sgm.qlik_dataflow_cpf.parse_cpf_json` valida CPF v2 y conserva en memoria el orden de los pasos,
la jerarquía de subflujos, los propietarios de puertos, las referencias de conectores y el texto de
cada bloque `code`. Rechaza identificadores duplicados y referencias de puerto o padre inválidas.
El lector no ejecuta, modifica ni persiste el proyecto o el SAS. No copia nombres de clientes,
credenciales ni contenidos del inventario al repositorio.

## Clasificación de nodos CPF

En una segunda muestra exploratoria, independiente de la muestra de 300 proyectos, se leyeron 30
CPF por cada ZIP (90 en total). Los 90 documentos eran versión 2. En sus flujos se contaron 4.950
nodos: `code` (4.209), `job` (324), `query` (253), `task` (151) e `import` (13). Aparecieron 5.630
conectores; todos tenían una fuente y un destino en esta muestra. Los parámetros de nodos
incluyeron claves comunes (`server`, `target`, `action`, `priority`) y grupos específicos de query,
task e import.

La cifra de nodos describe solo esos 90 proyectos: no es prevalencia en los 4.828 CPF ni porcentaje
traducible. `node_inventory()` informa tipos y nombres de parámetros sin retener sus valores, ya
que `serializedData`, rutas y configuración podrían incluir datos sensibles. Se necesita estudiar
la estructura segura de esos parámetros antes de convertir `query`, `task` o `import` a IR.

## Siguiente trabajo recomendado

1. Analizar contratos de parámetros para `query`, `task` e `import` con datos sintéticos y decidir
   qué campos se pueden retener sin exponer rutas, credenciales ni valores del cliente.
2. Convertir `query` a IR en un subconjunto acotado solo si el CPF contiene SQL explícito y se
   preservan entradas, salidas, conexiones y orden.
3. Traducir un subconjunto de bloques SAS extraídos solo cuando la estructura del flujo CPF y la
   evidencia SAS/Qlik permitan preservar entradas, salidas y orden.
4. Revisar primero `SCAN` y `PROC TRANSPOSE` por frecuencia observada, sin inferir equivalencia por
   la sola presencia del nombre de la sentencia.

## Límites de esta medición

El porcentaje estructural del traductor sigue medido sobre el corpus fijo de 388 casos `.dfw` del
proyecto. Este inventario no se incorporó a ese denominador y no se contó como mejora de traducción.
La cantidad de proyectos CPF semánticamente traducibles y ejecutables en Qlik permanece sin medir.
