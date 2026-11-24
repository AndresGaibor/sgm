# Validación semántica de `INTNX` en Qlik DataFlow

**Estado:** fixture listo para ejecutar en el tenant por el responsable autorizado del validador.
La sesión actual no tiene CLI ni contexto de Qlik configurados; no se ha enviado nada al tenant.

## Alcance

La validación debe comprobar ejecución y valores, no solo el estado `validity` del grafo. El comando
`dfemu validate --remote --apply` clona un flujo base y consulta si Qlik acepta su estructura; no
carga filas ni compara resultados de las expresiones. El emulador local de `dataflow-local` tampoco
traduce todavía `AddMonths`, `WeekStart/End`, `MonthStart/End`, `QuarterStart/End` o `YearStart/End`
en `Calculate fields`.

## Archivos de prueba

- `../../tests/fixtures/qlik_dataflow/intnx_entrada.csv`: seriales de fecha SAS y desplazamientos.
- `../../tests/fixtures/qlik_dataflow/intnx_esperado.csv`: resultados SAS esperados para comparar por
  `case_id`. Cada columna `expected_*` corresponde a la expresión de igual sufijo.
- `intnx_esperado.csv` usa `__QDF_NULL__` para ambos argumentos missing. Al configurar la fuente,
  indica al conector que ese símbolo se interprete como NULL; las celdas CSV vacías no prueban un
  NULL explícito. Normaliza los NULL de salida antes de comparar.

Las filas cubren enero de 2023 y 2024, febrero bisiesto, fin de mes/trimestre/año, semana de domingo,
alineaciones de inicio/`SAME`/fin, desplazamiento cero, positivo y negativo, `DAY` positivo/negativo,
fecha missing e incremento missing. `fecha_sas` contiene enteros seriales desde 1960-01-01, no texto
formateado. Por ejemplo, `23406` representa 2024-01-31; la fecha Qlik correspondiente tiene un
serial 21.916 días mayor.

## Expresiones a ejecutar

Crea un DataFlow temporal con `Source` sobre `intnx_entrada.csv`, un `Calculate fields` con las
siguientes columnas calculadas y un destino CSV temporal. Conserva `case_id`, `fecha_sas` e
`incremento` en la salida.

| Campo calculado | Expresión Qlik |
|---|---|
| `actual_day` | `[fecha_sas] + [incremento]` |
| `actual_week_begin` | `WeekStart([fecha_sas] + 21916, [incremento], 6) - 21916` |
| `actual_week_same` | `[fecha_sas] + 7 * [incremento]` |
| `actual_week_end` | `Floor(WeekEnd([fecha_sas] + 21916, [incremento], 6)) - 21916` |
| `actual_month_begin` | `MonthStart([fecha_sas] + 21916, [incremento]) - 21916` |
| `actual_month_same` | `AddMonths([fecha_sas] + 21916, [incremento]) - 21916` |
| `actual_month_end` | `Floor(MonthEnd([fecha_sas] + 21916, [incremento])) - 21916` |
| `actual_qtr_begin` | `QuarterStart([fecha_sas] + 21916, [incremento], 1) - 21916` |
| `actual_qtr_same` | `AddMonths([fecha_sas] + 21916, 3 * [incremento]) - 21916` |
| `actual_qtr_end` | `Floor(QuarterEnd([fecha_sas] + 21916, [incremento], 1)) - 21916` |
| `actual_year_begin` | `YearStart([fecha_sas] + 21916, [incremento], 1) - 21916` |
| `actual_year_same` | `AddMonths([fecha_sas] + 21916, 12 * [incremento]) - 21916` |
| `actual_year_end` | `Floor(YearEnd([fecha_sas] + 21916, [incremento], 1)) - 21916` |

## Criterios de aceptación

1. Declara `fecha_sas` numérico y `incremento` entero; configura `__QDF_NULL__` como NULL antes de
   convertir los campos. Comprueba que la fuente conserva los enteros de fecha SAS y no los
   interpreta como serial Qlik. Registra el nombre/tipo/configuración del conector.
2. Ejecuta el DataFlow en el tenant y guarda el CSV de salida. Asegura que haya una fila de salida
   por cada `case_id` y que todas las columnas `actual_*` coincidan exactamente con la columna
   `expected_*` correspondiente; normaliza representación de números y NULL antes de comparar.
3. Registra las diferencias, el error por expresión, si existe, el conector y la configuración de
   `NULLINTERPRET`. No cambies la entrada ni los esperados para hacer coincidir resultados.
4. `INVALID` o `REJECTED` en validación estructural es fallo de configuración. Un grafo `VALID` sin
   ejecución/CSV es solo aceptación estructural y no cierra la prueba semántica.
5. Usa un espacio de pruebas y objetos temporales con prefijo `emu_`; elimina solo los objetos que
   este ensayo creó y verifica la limpieza.

## Resultado que debe regresar el validador

Devuelve el CSV, el estado estructural remoto, versión/conector, configuración de NULL, lista de
diferencias y confirmación de limpieza. Hasta entonces las 13 formas mapeadas siguen `parcial` y no
se amplían `INTNX` ni se declaran equivalentes.
