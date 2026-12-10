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

## Siguiente trabajo recomendado

1. Clasificar los nodos CPF además de `code` (entradas, consultas, joins, importaciones y tareas) y
   determinar qué información puede convertirse a la IR existente sin perder conectividad.
2. Crear un corpus de prueba sintético y métricas de lectura que no incluyan código propietario.
3. Traducir un subconjunto de bloques SAS extraídos solo cuando la estructura del flujo CPF y la
   evidencia SAS/Qlik permitan preservar entradas, salidas y orden.
4. Revisar primero `SCAN` y `PROC TRANSPOSE` por frecuencia observada, sin inferir equivalencia por
   la sola presencia del nombre de la sentencia.

## Límites de esta medición

El porcentaje estructural del traductor sigue medido sobre el corpus fijo de 388 casos `.dfw` del
proyecto. Este inventario no se incorporó a ese denominador y no se contó como mejora de traducción.
La cantidad de proyectos CPF semánticamente traducibles y ejecutables en Qlik permanece sin medir.
