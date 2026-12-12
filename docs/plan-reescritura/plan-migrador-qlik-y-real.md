# Plan del migrador Qlik y del corpus real

Este documento es la hoja operativa de `MG-Q1` a `MG-Q9` del plan maestro
[`plan-migrador-general.md`](plan-migrador-general.md). Mantiene la frontera del producto: librería Python y
CLI, sin tenant Qlik, sin API web y sin secretos. Talend solo se usa desde `src/sgm/backend_talend/`.

## Objetivo y contrato

El migrador recibe SAS o CPF sin configuración obligatoria y puede producir Talend, Qlik Script o DataFlow.
Cada paso conserva evidencia de líneas y termina en `traducido`, `parcial`, `pendiente:<codigo>` o
`error:<tipo>`. La comprobación C2 exige, por proyecto:

```text
origen = traducido + parcial + pendiente
```

Un error de conservación es un fallo medido, no una pendiente silenciosa. Las equivalencias se agregan solo
cuando existe documentación de SAS o Qlik y una prueba que las ejercita. La configuración y las credenciales
se dejan como contextos; nunca se inventan valores.

## MG-Q1. Referencia Qlik versionada

1. Descargar desde `help.qlik.com` las páginas de sentencias, prefijos, funciones, variables, expansiones,
   conexiones, QVD y DataFlow enumeradas en el plan maestro.
2. Crear `tools/referencia/qlik_fuentes.py` y `tools/referencia/qlik_descargar.py`.
3. Guardar cada página como `docs/referencia/qlik/<slug>.md`, con URL y fecha, sin menú de navegación.
4. Generar `docs/referencia/qlik/INDEX.md` y `README.md`; una descarga repetida debe ser reproducible.

**Cierre:** cada regla Qlik posterior cita un slug del índice; el descargador y sus pruebas funcionan sin
Studio ni tenant.

## MG-Q2. Catálogo Qlik

1. Crear `rules/qlik/catalogo/{sentencias,prefijos,funciones,dataflow}.yaml`.
2. Crear `schemas/rules/catalogo_qlik.schema.json`.
3. Cada entrada lleva `id`, `nombre`, `fuente`, `estado` (`usada`, `no_usada` o `prohibida`) y `contexto`
   (`script`, `dataflow` o ambos).
4. Diferenciar las funciones admitidas en Calculate fields de las exclusivas de Script.
5. Añadir `tests/unit/test_catalogo_qlik.py` para fuentes existentes e IDs únicos.

**Cierre:** ninguna equivalencia sale del catálogo sin fuente y contexto.

## MG-Q3. ControlIR

1. Añadir `src/sgm/control/modelo.py` con expresiones, bloques, variables, condiciones, bucles, pasos de
   datos, SQL de motor, llamadas, includes, comandos, notificaciones, transferencias, abortos y pendientes;
   todas las entidades llevan `Evidence`.
2. Proteger y restaurar referencias de macro supervivientes en `src/sgm/frontend/macro_refs.py`.
3. Cambiar la expansión dinámica de macros para emitir control estructurado: `if`, `else`, `repeat`, variables
   desde datos, llamadas externas y ejecuciones dinámicas no modelables.
4. Construir el árbol con `src/sgm/control/lift.py` y conectar `Plan.control` desde `compile_file()`.
5. Parsear expresiones de `%eval`, `%sysevalf`, `%if` y `%sysfunc`; lo no demostrado queda como pendiente.
6. Cubrir `%if` dinámico, `%do` dinámico, `SELECT INTO`, `CALL SYMPUT`, pass-through, macros externas e
   includes con `tests/unit/test_control_*.py`.

**Cierre:** los destinos consumen el mismo árbol y los operadores existentes siguen siendo compatibles.

## MG-Q4. Entrada real común

1. Mover el lector CPF a `src/sgm/ingest/cpf.py`; la CLI y los traductores no duplican el parser.
2. Reutilizar la estructura CPF para bloques, parámetros, nombres sanitizados y evidencias.
3. Seleccionar familias de versiones por fecha `modified`, con desempate estable; `--familias todas` queda
   disponible para auditoría.
4. Añadir caché por hash de bloque y versión de reglas; una repetición no recompila bloques idénticos.
5. Unificar `sgm migrar` para archivo, carpeta, `.zip` y CPF, conservando la degradación por proyecto.

**Cierre:** inventario y traducción comparten ingest, la selección es determinista y C2 se verifica en los
fixtures CPF.

## MG-Q5. SQL de motor y construcciones frecuentes

1. Representar `EXECUTE (...) BY motor` y `SELECT ... FROM CONNECTION TO` en ControlIR sin ejecutar el SQL.
2. Traducir las construcciones frecuentes del inventario: joins, agregados, sort, deduplicación, merge,
   `PROC APPEND`, `PROC TRANSPOSE`, `PROC SUMMARY`, `PROC FREQ`, formatos y pasarelas de archivo.
3. Para cada regla, citar la página SAS correspondiente y conservar un código cerrado de pendiente cuando no
   exista equivalencia segura.
4. Añadir casos sintéticos por familia y medirlos con `tools/medir_real.py`.

**Cierre:** el motor no se confunde con un operador visual; cada salida conserva esquema, orden y evidencia.

## MG-Q6. Emisor Qlik Script

1. Compartir expresiones entre destinos: nulos, fechas, strings, agregados, `ApplyMap`, `Peek`, `Previous`,
   `Exists`, `AutoNumber` y expansiones de dólar documentadas.
2. Emitir pendientes cerrados para funciones o sentencias sin equivalente documentado.
3. Crear modelo de Script con cargas, SQL, variables, control, subrutinas, includes y stores.
4. Escribir `.qvs`, manifiesto, decisiones tomadas y pendientes en disco; nunca emitir credenciales.
5. Conectar fuentes y destinos mediante parámetros de contexto, no rutas ni nombres codificados.
6. Exponer `sgm migrar --destino qlik-script` junto a `qlik-dataflow` (el comando `sgm qlik` se retiró en el hito 393q).

**Cierre:** una entrada CPF produce Script reproducible, revisable y sin dependencias de tenant.

## MG-Q7. Verificación sin tenant

1. Validar sintaxis, referencias, variables, cargas, rutas, ciclos y códigos cerrados estáticamente.
2. Crear un simulador de referencia para el subconjunto semántico probado, con datos sintéticos y comparación
   independiente.
3. Integrar el corpus por familia; cada caso conserva estado, evidencia y diferencia.
4. Ejecutar C2 y rechazar solo el proyecto afectado, nunca abortar el lote.

**Cierre:** los casos traducibles pasan el simulador; los restantes tienen pendiente explícita y no hay
`error:conservacion` en los casos cerrados.

## MG-Q8. DataFlow y modo mixto

1. Reorganizar el mapper DataFlow alrededor de ControlIR y del catálogo Qlik.
2. Consumir el árbol común sin duplicar parser, expansión ni expresiones.
3. Particionar un programa mixto: DataFlow para el subgrafo compatible y Script para control o brechas,
   conservando aristas y transferencia parametrizada.
4. Reportar qué subgrafo no cabe en DataFlow y por qué; no inventar una cadena de componentes.

**Cierre:** `qlik-dataflow` conserva la traza y emite solo nodos confirmados; el modo mixto es determinista.

## MG-Q9. Talend, calidad y entrega

1. Emitir ControlIR a Jobs Talend con la menor cantidad de componentes, contexto, errores y registro.
2. Completar E/S frecuente y segmentación de Jobs, padre, hijos y joblets sin romper la salida existente.
3. Validar en lote con archivos; Studio es la compuerta final del hito, no parte de la iteración diaria.
4. Medir C1, C2, C3, C4, C5, C6, C7 y C8; revisar seguridad, rendimiento y determinismo.
5. Ejecutar `uv run ruff check .` y `uv run python tools/ci.py`; actualizar `PROGRESS.md` y cerrar con un
   commit `hito Nq: <resumen>`.

**Cierre:** las metas de C8 son cero `error:*` en C2, al menos 95 % de sentencias ponderadas traducidas o
parciales en Qlik Script y al menos 90 % en Talend; todo pendiente restante pertenece a una lista cerrada.

## Orden y restricciones

- Fase 0 fija la medición antes de cambiar la semántica; sus artefactos son numéricos y saneados.
- MG-Q1 y MG-Q2 pueden ejecutarse en paralelo con MG-Q3; MG-Q4 es la entrada común para las fases posteriores.
- MG-Q5 precede a los emisores; MG-Q6 y MG-Q8 comparten expresiones y ControlIR.
- MG-Q7 se ejecuta antes de afirmar cobertura; MG-Q9 cierra todos los destinos.
- No se commitean cambios de `openspec/changes/` salvo petición explícita del usuario.
