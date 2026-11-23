# Prueba de `COUNT` con missing SAS y NULL Qlik

**Estado:** preparada para validación del responsable de `dataflow-local`; todavía no ejecutada en un tenant.
**Fixture SAS:** [`count_missing_null.sas`](../../tests/fixtures/qlik_dataflow/count_missing_null.sas)
**Fixture CSV:** [`count_missing_null.csv`](../../tests/fixtures/qlik_dataflow/count_missing_null.csv)

## Qué debe decidir

SAS `COUNT(*)` cuenta todas las filas. SAS `COUNT(campo)` excluye numeric missing y character missing. Qlik Aggregate ofrece una operación `Count` sobre campos, pero hace falta registrar en una ejecución real si cuenta NULL, texto vacío y blancos de una fuente de archivo.

La prueba no debe inferir que `COUNT(*)` equivale a `Count(campo)` por el nombre de la operación. `row_id` es un control no missing del fixture y sirve únicamente para observar `Count(row_id) == COUNT(*)` en estas filas. No habilita esa traducción para programas arbitrarios que no demuestren una columna no missing.

## Datos y resultado esperado SAS

Hay cinco filas. `numeric_value` contiene los valores 10 y 2; las otras tres son missing, incluida una missing especial `.A`. `char_value` contiene `alpha`, `beta` y `gamma`; las otras dos son character missing.

Resultado global esperado:

| SAS | Resultado |
|---|---:|
| `COUNT(*)` | 5 |
| `COUNT(numeric_value)` | 2 |
| `COUNT(char_value)` | 3 |

Resultado por grupo:

| Grupo | `COUNT(*)` | `COUNT(numeric_value)` | `COUNT(char_value)` |
|---|---:|---:|---:|
| A | 2 | 1 | 1 |
| B | 3 | 1 | 2 |

El CSV contiene `__QDF_NULL__` en `char_explicit_null` para separar un NULL intencional de la celda vacía de `char_sas_missing`. En Qlik, configurar esa cadena como interpretación de NULL para la fuente de prueba. Si DataFlow no permite esa configuración para el tipo de fuente elegido, usar una tabla de prueba que contenga NULL nativo y mantener por separado el campo vacío.

## Procedimiento para la herramienta validadora

1. Crear una fuente temporal con el CSV y comprobar que `row_id` es no missing, `numeric_value` es numérico, `__QDF_NULL__` se interpreta como NULL y `char_sas_missing` conserva el comportamiento que DataFlow realmente asigna a una celda vacía.
2. Crear dos agregados: uno global y otro agrupado por `group_key`. Para cada uno, aplicar `Count` a `row_id`, `numeric_value`, `char_sas_missing` y `char_explicit_null`.
3. Ejecutar en el tenant de prueba y guardar las filas de salida, la configuración de la fuente y el resultado de `dfemu validate`/`dfemu compare` si se usa el harness local.
4. Repetir la corrida si la fuente cambia: el resultado de texto vacío puede depender del conector y su interpretación de NULL.

## Registro que debe devolver el validador

Para poder decidir la equivalencia, devolver el archivo de resultados o completar este registro con la versión de Qlik, el conector, la configuración usada para `__QDF_NULL__` y los resultados globales y agrupados. Escribir `no disponible` si la interfaz solo valida la estructura del grafo.

| Campo | Global | Grupo A | Grupo B |
|---|---:|---:|---:|
| `Count(row_id)` | 5 | 2 | 3 |
| `Count(numeric_value)` | 2 | 1 | 1 |
| `Count(char_sas_missing)` | por medir | por medir | por medir |
| `Count(char_explicit_null)` | por medir | por medir | por medir |

Registrar también `Count` sobre el campo con `__QDF_NULL__` antes y después de interpretar el centinela como NULL, si el componente permite ambas configuraciones. No reemplazar `por medir` con el esperado SAS: esos valores son precisamente la evidencia pendiente.

## Criterio para habilitar traducción

- `COUNT(*)`: solo si se demuestra un componente de conteo de filas sin campo o la IR demuestra un campo no missing y el traductor puede usarlo sin alterar proyección, grupos ni tipos.
- `COUNT(campo)`: solo si las ejecuciones confirman los resultados globales y por grupo para campo numérico, missing especial, carácter blanco, cadena vacía y NULL; si varía por conector, mantenerlo pendiente o requerir un contrato de fuente que pruebe la conversión.
- Si el validador solo devuelve `VALID/INVALID` del grafo y no resultados de ejecución, la prueba todavía no decide equivalencia semántica.

## Límite de la ejecución local

El emulador actual de `dataflow-local` valida el `.dfw` y ejecuta `Count(field)` mediante DuckDB. Sobre una copia de estos datos en la que las celdas vacías se leen como NULL, devolvió `Count(row_id)=5`, `Count(numeric_value)=2` y `Count(char_value)=3`. Esa corrida verifica el fixture y el emulador; **no** comprueba la semántica de Qlik Cloud. El emulador no distingue una celda vacía de un NULL explícito al leer CSV, así que la separación requiere la ejecución tenant descrita arriba.

## Evidencia

- SAS SQLPROC, `Counting Nonmissing Values` y `Counting All Rows`, p. 82; missing en agregados, p. 83: [`sqlproc.INDEX.md`](../referencia/sas/sqlproc.INDEX.md).
- Qlik: [Aggregate processor](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-aggregate.htm) y [NULL value handling](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/null-value-handling.htm).
