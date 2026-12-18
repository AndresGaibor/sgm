# Avance sobre el corpus real (18 de diciembre de 2026)

Qué parte del corpus real del cliente traduce hoy el migrador a Qlik, con el método, las cifras
y lo que falta. Es una medida **estructural** del traductor: cuenta líneas SAS cuyos pasos
quedaron traducidos, parciales o pendientes. **No es una equivalencia ejecutada en Qlik**: no hubo
tenant, no se importó ningún `.dfw` y no se corrió ningún script.

## Método

- `tools/medir_real.py` sobre `Proyectos_1.zip`, `Proyectos_2.zip` y `Proyectos_3.zip`: 4.424
  proyectos (últimas versiones de cada familia), de los que 3 son ilegibles.
- Cada paso SAS pesa por sus líneas. Un paso es `traducido` si todo lo que emitió está soportado,
  `parcial` si alguna sentencia lleva una salvedad documentada y `pendiente` si quedó sin
  traducir con su código. Se verifica `origen = traducido + parcial + pendiente` en cada proyecto.
- Sin biblioteca externa de macros (el cliente no la aportó): `%include` y las macros que no
  están definidas en el proyecto quedan pendientes.
- Destinos: `qlik-script`, `qlik-mixto` (tramos de datos puros a `.dfw`, el resto en script; tope
  de 15 procesadores por `.dfw`), `qlik-dataflow` y `talend`. Los JSON completos están en
  `metrics/real/traduccion-<destino>.json`.

## Resultado completo (4.424 proyectos, 9.293.003 líneas)

| Destino | 13-dic (405q) | 18-dic, antes | 18-dic, final (hito 438s) |
|---|---|---|---|
| `qlik-script` | 73,8 / 16,3 / 9,9 | 73,81 / 16,31 / 9,89 | **74,24 / 18,99 / 6,77** |
| `qlik-mixto` | sin medición | sin medición | **74,26 / 18,81 / 6,93** |
| `qlik-dataflow` | 19,9 / 4,9 / 75,2 | 28,04 / 7,01 / 64,95 | **31,15 / 6,65 / 62,20** |
| `talend` | 0,4 / 22,9 / 76,7 | 0,39 / 22,90 / 76,71 | 0,39 / 22,90 / 76,71 |

Cada celda es traducido / parcial / pendiente, en % de líneas. Sin errores ni fallos de
conservación en ninguno de los cuatro destinos.

**Meta C8 de `qlik-script` (traducido + parcial ≥ 95 %): no se cumple.** Hoy es **93,23 %**
(antes 90,12 %); faltan 1,77 puntos. `qlik-mixto` queda en 93,07 %.

`talend` no se tocó en esta serie (cambia solo si lo hace el frontend, y no cambió su salida).

### Proyectos completos

| Destino | sin pendientes ni parciales | sin pendientes |
|---|---:|---:|
| `qlik-script` | 334 | 472 |
| `qlik-mixto` | 336 | 471 |
| `qlik-dataflow` | 55 | 75 |
| `talend` | 1 | 38 |

### Modo mixto

- 103.257 líneas (1,11 %) van a DataFlow, en 4.223 tramos; el mayor tiene 15 procesadores (el tope).
- El tope de 15 procesadores se aplica así: una secuencia larga se parte en tramos encadenados por
  QVD, y un operador que por sí solo supera 15 procesadores no va a DataFlow y queda en el script.
  Ese segundo caso es el que más reduce la cobertura DataFlow (en un proyecto de prueba de 5 MB,
  de 14.496 a 140 líneas) y es la contrapartida de la decisión de no generar `.dfw` grandes.

## Muestra 1 de cada 8 (553 proyectos) por hito

Traducido / parcial / pendiente, en % de líneas.

| Hito | `qlik-script` | `qlik-mixto` |
|---|---|---|
| 434s (línea base) | 74,35 / 15,97 / 9,69 | 74,14 / 16,17 / 9,69 |
| 435s cascadas, QVD, orden con tipo, join con clave renombrada | 74,91 / 17,69 / 7,40 | 74,81 / 17,64 / 7,54 |
| 436s expresiones de macro y globales | 75,26 / 17,67 / 7,08 | 75,16 / 17,62 / 7,23 |
| 437s funciones, SQL, DATALINES, PROC sin efecto | 75,20 / 18,20 / 6,60 | 75,12 / 18,13 / 6,75 |

La caída de `pendiente` viene sobre todo de 435s (cascadas: un paso pendiente ya no arrastra a
sus consumidores, que quedan `parcial` con `Q-ENTRADA-PENDIENTE`). Por eso `parcial` sube: el
siguiente paso para llegar a `traducido` es resolver el paso pendiente de origen.

## Lo que queda

Pendientes con más líneas en el corpus completo (`qlik-script`):

| Código | Líneas | Motivo y qué haría falta |
|---|---:|---|
| `P-MACRO-EXPR` | 108.844 | Expresión de macro sin modelo (indirecciones `&&x&i`, funciones de macro sin equivalente). Hace falta ampliar el modelo de `expr_macro.py` caso por caso. |
| `Q-EXPRESION-NO-ENTENDIDA` | 75.199 | Sentencias de DATA step que el analizador no entiende, en parte porque `CALL SYMPUT` o `%sysfunc` las parten. [INFERENCIA: causa no desglosada en esta serie.] |
| `P-MACRO-EXTERNA` | 63.393 | La macro no está definida en el proyecto. Depende de la biblioteca de macros del cliente, que no se aportó (decisión del usuario: se queda pendiente). |
| `Q-DATALINES-FORMA` | 61.665 | `DATALINES` con filas que no cuadran con el `INPUT` (comas dentro del valor, más o menos campos). Con valores entre comillas o campos de ancho fijo no hay equivalente demostrado. |
| `Q-PARSE_ERROR` | 61.346 | `PROC SQL` que el analizador no entiende (por ejemplo `monotonic()` dentro de una expresión). |
| `Q-ESCRITURA-SIN-ORIGEN` | 57.627 | Escritura sin tabla de origen enlazada. [INFERENCIA: el lowering no conecta el origen; no se desglosó.] |
| `Q-SENTENCIA_NO_SOPORTADA` | 43.096 | `CREATE` que no es `CREATE TABLE … AS SELECT`. |
| `Q-FORMATO-ENTRADA` | 26.710 | Entrada con formato o por columnas fijas sin equivalente demostrado. |
| `Q-PROC_NO_SOPORTADO` | 26.564 | Sentencia SQL no reconocida. |
| `P-SENTENCIA-GLOBAL` | 25.027 | Sentencia global sin modelo. `%return` queda así adrede: sale de la macro y quitarlo cambiaría el flujo. |

Parciales más frecuentes (muestra 1/8, medida por sentencias con las líneas de su evidencia: orden
relativo, no porcentaje):

- `Q-ENTRADA-PENDIENTE`: hereda un paso pendiente. Se resuelve resolviendo el paso de origen.
- `Q-JOIN-FALTANTES`: SAS empareja faltante con faltante, Qlik no une NULL. Decisión del usuario:
  se queda parcial.
- `Q-FALTANTES-ORDEN`: solo cuando se desconoce el tipo de la columna. [INFERENCIA: inferirlo del
  esquema lo reduciría; no se probó.]
- `Q-EXCEL-COMO-CSV`, `Q-SCAN-DELIMITADORES`, `Q-TRANSPOSE-ID-DINAMICO`, `Q-DATALINES-INLINE`.

Otras causas conocidas que no se tocaron: la introspección de WORK (`P-WORK-INTROSPECCION`),
funciones sin página Qlik (por ejemplo `fix`, y las de renombrar o quitar campos) y la
equivalencia de los formatos de fecha poco comunes.

## Lo que no se validó

- No hubo tenant de Qlik: ningún script se cargó ni se ejecutó, y no se compararon resultados.
- No se importó ningún `.dfw` en Qlik Cloud; el modo mixto solo se probó como generación y
  conservación de la medida.
- Las lecturas de bibliotecas SAS suponen sus tablas exportadas a QVD
  (`vRuta_<LIB>`); está en `configuracion-pendiente.md` de cada salida.
- `traducido` significa «emitido sin salvedad documentada», no «equivalente comprobado».
