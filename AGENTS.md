# AGENTS.md

Instrucciones para agentes de IA que trabajen en `sgm-v2`.

## Prohibido en esta tarea

1. **MCP y CLI de Talend: permitidos (decisión del usuario, 5 de noviembre de 2026).** Se pueden usar `talend-mcp` (por MCP o por su CLI `talend`) para crear, compilar, ejecutar y verificar Jobs, y desde el producto solo a través de `src/sgm/backend_talend/`. El núcleo de `sgm` no debe depender de ellos: tiene que seguir escribiendo los Jobs sin Studio abierto. Sigue prohibido copiar `mcp/`, `contract/` ni `talend_adapter/` del repositorio viejo, agregar la dependencia de Python `mcp` o crear `.mcp.json` en este repositorio.
2. Nada de API web ni frontend. Solo librería Python y CLI.
   **Excepción aprobada por el usuario (hito 43):** `sgm flujo` escribe un HTML estático de revisión
   (`<programa>.flujo.html`) con CSS y SVG en línea. No tiene scripts, servidor ni recursos externos,
   y no cambia el plan ni la guía. Es una vista de cómo funciona el programa, no una traducción.
3. No conectarte a Impala ni a ninguna base. Los esquemas salen de un archivo JSON local (`env/schemas.json`).
4. No modificar el repositorio viejo (`migrador-sasgrid-qlik`). Solo leerlo y copiar.
5. Commits locales, uno por hito, con el mensaje `hito N: <resumen>`.
6. No inventar datos: si el SAS no demuestra un tipo, una columna, un valor o una equivalencia, queda como pendiente con su motivo.
7. No guardar secretos. Nunca copiar una contraseña en claro de `proc pwencode in='...'`; se reemplaza por `'***'`.
8. No borrar ni debilitar pruebas para que pasen. Si una prueba falla, se arregla el código o se anota el bloqueo.
9. No usar nombres de scripts de ejemplo (`cod1`, `cod2`, `cars_poc`, `exogena`, `split2`, `split3`, `executeBulkload`, `waitForBulkLoads`, `bulkload_generic`) dentro de `src/` ni de `rules/`. Las reglas se basan en estructura o comportamiento. `tests/unit/test_no_script_specific_names.py` lo vigila.

## Documentación de referencia

Las equivalencias no se inventan: cada regla del traductor se apoya en una página de la
documentación de SAS. Está en `docs/referencia/`; el estado y la deuda de cada guía, en
`docs/referencia/README.md` y `docs/referencia/catalogo-sas.md`.

- **14 guías** en `docs/referencia/sas/`, cada una con tres archivos: `<docset>.pdf` (no
  versionado), `<docset>.txt` (texto con marcas `<!-- página N -->`) y `<docset>.INDEX.md`
  (sección → página, sacado de los marcadores del PDF). Las páginas de Talend, por componente, en
  `docs/referencia/talend/`.
- **No leas el PDF ni el `.txt` entero.** Busca la sección en el `.INDEX.md` y luego la página en el
  `.txt`: `grep -n "<!-- página 265 -->" docs/referencia/sas/lesysoptsref.txt`.
- Qué guía para qué: `lrcon` = semántica (qué significa una comparación, un missing); `lestmtsref` =
  sintaxis de cada sentencia; `lefunctionsref` = funciones; `leforinforref` = formats e informats
  (el docset es `leforinforref`, con `forinfor`: `leforinfref` no existe y da 404); `sqlproc` =
  `PROC SQL`; `proc` = los demás procedimientos; `lesysoptsref` = opciones de sistema;
  `ledsoptsref` = opciones de data set; `mcrolref` = macros; `lepg` = uso y ejemplos; `gridref`,
  `hostunx` y `connref` = Grid, UNIX y CONNECT (`SIGNON`, `RSUBMIT`, `PROC UPLOAD`); `acpcref` =
  interfaces SAS/ACCESS a archivos de PC, incluidos `PROC IMPORT` y `PROC EXPORT` para Excel.
- `tools/referencia/`: `fuentes.py` es el catálogo de docsets y sus dos formas de URL; `descargar.py`
  baja; `indice.py` y `texto.py` generan el `.INDEX.md` y el `.txt` (necesitan `pypdf`:
  `uv run --with pypdf`); `verificar.py` cruza `rules/talend/components.json` con las páginas.
- `rules/sas/catalogo/*.yaml` dice qué está cubierto y con qué página. Esquema:
  `schemas/rules/catalogo.schema.json`; cada entrada exige `id`, `nombre`, `fuente` (`<pdf>, p. N`) y
  `estado`. Los estados significan: `reconocida` = el traductor ya lo convierte, venga de una regla
  YAML o de la tabla de `src/sgm/expressions/`; `no_reconocida` = lo conoce y no lo convierte;
  `no_verificada` = existe en la guía y el repo no lo trata; `dentro_de_select` = solo se acepta en
  ese contexto.
- **Si no hay página, no hay equivalencia:** se emite `Pendiente:` con el motivo, nunca un valor
  supuesto. `docs/opciones-de-sistema.md` es una decisión tomada así.
- Lo vigilan `tests/unit/test_catalogo_sas.py` (toda página citada tiene que existir en el índice de
  su guía) y `tests/unit/test_referencia_tools.py`. Un catálogo con página inventada no pasa.
- Los `.pdf` están en `.gitignore` (unos 50 MB): no se commitean, se bajan con `tools/referencia/`.

## Planes y orden de lectura

Hay varios documentos de plan y **no dicen lo mismo**: leerlos en mal orden hace que un agente trabaje
sobre una secuencia de fases ya superada.

- **`docs/plan-reescritura/plan-migrador-general.md` es el plan maestro** (decisión DC-01 del usuario,
  5 de noviembre de 2026: el producto es un migrador general, cualquier SAS entra y salen Jobs de
  Talend). Define el «100 %» medible, las fases `MG-P0` a `MG-P14` con tareas `MG-Pn-mm`, y trae en su
  sección 11b el **porcentaje de avance** con su método. Todo trabajo nuevo se elige de ahí y se
  mide contra el corpus, no contra un programa. `client_large.sas` es un caso de prueba más.
  El reparto entre Andres y Byron (carriles, dueños de cada zona de código y letra de serie en los
  hitos) está en `docs/plan-reescritura/reparto-andres-byron.md`.
- **`docs/plan-reescritura/ruta-a-produccion.md` queda subordinado.** Es el detalle de la pista del
  programa grande (tareas `R<fase>-<n>`, niveles N1 a N3) y de la operación (F9). Se toma de ahí solo
  lo que el plan maestro absorbe o lo que él remite. Sus tareas `R7-xx` (traductor general) las
  reemplaza `plan-migrador-general.md`. Reemplaza el orden de trabajo de `tareas-agente.md` y de
  `plan-corpus-y-equivalencia.md`, que quedan como detalle.
- **`docs/plan-reescritura/plan.md`** trae la arquitectura (frontend → grafo de linaje → modelo de
  proceso → emisores) y la tabla «Estado por fase», que es la foto más reciente del avance.
- **`docs/plan-sgm-v2/`** sigue vigente para reparto (`01`), contratos (`05`), ciclo de huecos (`03`),
  puntos de extensión (`04`) y calidad (`06`). **Su secuencia de fases (`02-fases.md`) no:** quedó
  superada por `plan.md`, y su propio README lo advierte en la primera línea.
- Antes de tomar una tarea: `plan-migrador-general.md` (§0 y la fase de la tarea; consulta
  `ruta-a-produccion.md` solo si la tarea lo remite) y luego `PROGRESS.md`, que registra lo que pasó
  de verdad. El plan es la intención; `PROGRESS.md`, el hecho.
  Si el plan contradice el código, se corrige el plan o el código en el mismo cambio, nunca se deja la
  contradicción.
- Lo que depende del nombre del cliente va a `decisiones/<programa>.*.yaml`, nunca a `src/` ni a
  `rules/`.

## Numeración de hitos

- El número de cada hito es único en todo el repositorio: antes de escribir, busca el último
  `## Hito` de `PROGRESS.md` y suma uno.
- Una entrada publicada no se renumera: `docs/` la referencia por número.
- Sesiones en paralelo: cada serie toma una letra detrás del número, que va en el título y en el
  mensaje del commit (`hito 73c: ...`). `c` está tomada por el corpus y los contenedores;
  `b` quedó para el resto de las series viejas. Las letras no se reutilizan ni se quitan.
- El commit del hito lleva el mismo número que la entrada, con el mensaje `hito N: <resumen>`.

## Studio y `talend-mcp`

Si `sgm studio salud` no conecta, **no reinstales nada**: casi siempre es que el servidor MCP (puerto
3927) está apagado mientras Studio sí corre. Pasos y errores conocidos en
`docs/guia-validacion-studio.md`, sección 7. En este Windows, `uv run pytest` y `uv run sgm` pueden
bloquearse por Control de aplicaciones: usar `uv run python -m pytest` y `uv run python -m sgm.cli`.

`sgm studio salud` da un estado nombrado (`READY`, `NOT_RUNNING`, `WAITING_LOGIN`, `BRIDGE_DEAD`,
`MODAL_BLOCKING`, `BUSY`) y con `--recuperar` intenta una sola recuperación cuando el bridge está
caído. Si una validación no se puede hacer, `tools/corpus_studio.py` la deja en
`out/studio-pendientes.json` y `pendientes` la reintenta: un pendiente nunca cuenta como validado.

El usuario autorizó el 11 de noviembre de 2026 modificar `talend-mcp` para estas tareas (estado de
Studio, supervisor, diálogos autónomos y `talend_studio_ensure_ready`). La frontera se mantiene: el
núcleo de `sgm` no importa el MCP ni la CLI fuera de `src/sgm/backend_talend/`, y lo vigila
`tests/unit/test_backend_aislado.py`.

### Cuándo usar Studio (decisión del usuario, 17 de noviembre de 2026)

Studio es la compuerta final de un hito, no parte del ciclo diario. «Permitido» no significa «úsalo
en cada paso»: en las sesiones registradas, Studio y `talend-mcp` sumaron 5 112 llamadas y más de 12 h.

- **No abras Studio ni llames a `talend-mcp` mientras iteras.** Se usan solo al cerrar un hito o
  cuando el usuario lo pida. El ciclo diario es `--backend archivos`, `ruff` y las pruebas dirigidas.
- **Cada error que Studio encuentre se convierte, antes de arreglarlo, en una prueba estática**
  (XML bien formado, parámetros obligatorios del componente según `rules/talend/components.json`,
  conexiones coherentes, esquemas de columnas). Se vigila en `tests/unit/test_talend_humo.py` o en la
  prueba del componente. Studio no debe descubrir dos veces el mismo error.
- **Valida en lote:** junta los Jobs cambiados del hito y pásalos en una sola sesión con
  `tools/corpus_studio.py`, no uno por uno. Si Studio no está listo (`sgm studio salud`), el trabajo
  va a la cola de pendientes y el hito sigue; un pendiente nunca cuenta como validado.
- Cierra Studio al terminar la sesión de validación.

## Forma de trabajar

- Lee antes de escribir. Los archivos grandes (`client_large.sas`, unos 800 KB) no se leen enteros: usa búsqueda y lecturas por rango de líneas.
- Archivos pequeños, una responsabilidad. Si un archivo pasa de 300 líneas, divídelo.
- Código e identificadores en inglés. Comentarios, docstrings, mensajes de usuario y documentación en español.
- Mientras iteras: `uv run python -m pytest -q tests/unit/test_x.py` para el archivo que editas, y
  `uv run python tools/pruebas_incrementales.py` para todo lo afectado por tus cambios. `--listar`
  dice cuáles sin correrlos. Nunca `pytest` sobre `tests` entera ni `-n 4 tests`: es la suite completa.
- Ante una prueba roja: `uv run python -m pytest -q -n0 --lf`, no `tools/ci.py`. El cierre se corre
  una vez, cuando lo rojo ya pasa.
- Orden del cierre: primero la entrada de `PROGRESS.md`, después `uv run python tools/ci.py`, después
  el commit. Editar algo después del cierre cambia la huella y obliga a repetirlo.
- `tools/ci.py` corre `ruff`, la suite incremental, el oráculo y `qlik-script`; fuerza la suite
  completa sin caché cada 24 h o si cambian `pyproject.toml`, `uv.lock` o las herramientas de caché.
  `--completo` la fuerza a mano; `--tablero` añade la fotografía informativa.
- `tools/medir_real.py` reutiliza la medida de cada proyecto mientras no cambie el código de su
  destino (`out/.cache/medir_real/`); `--sin-cache` la ignora. No repitas una medida sin cambio de código.
- Para esperar algo largo usa la espera en segundo plano de tu herramienta (`run_in_background` o
  `Monitor` en Claude Code; `bash` en segundo plano y `wait` en omp); nunca bucles de `sleep`.

- **El commit está bloqueado sin cierre verde.** `.githooks/pre-commit` compara la huella del árbol
  con la que se validó y rechaza el commit si falta el cierre de `tools/ci.py` en verde, o si se editó algo después del cierre. Se instala una vez por copia con
  `uv run python tools/instalar_ganchos.py`. `uv run python tools/validacion.py estado` dice qué
  falta y `historial` muestra los intentos; el detalle queda en `.cache/validacion/`. No uses
  `git commit --no-verify`.
- `PROGRESS.md` se actualiza al cerrar cada hito: fecha, qué se hizo, pruebas, métricas, bloqueos y decisiones.
- Si una decisión de diseño no está en el prompt, elige la opción más simple que respete las reglas y anótala en `PROGRESS.md` bajo "Decisiones".
- **Pocos componentes (decisión del usuario, 17 de noviembre de 2026).** Un Job emite los menos componentes de Talend que pueda: un `tMap` o un `tJavaRow` antes que una cadena de varios. Lo que no cabe así queda como `Pendiente:` con su motivo; no se inventa una cadena de componentes.
- Dependencias permitidas: `networkx`, `typer`, `pyyaml`, `pydantic` (opcional). Dev: `pytest`, `pytest-xdist`, `ruff`. Cualquier otra se anota en "Decisiones".

## Flujo obligatorio: OpenSpec + Superpowers

Todo trabajo de código se hace con las dos herramientas, sin excepción. OpenSpec está configurado en
español (`openspec/config.yaml`): los artefactos se escriben en español, y los títulos estructurales
y las palabras SHALL/MUST quedan en inglés porque el validador los exige.

1. **OpenSpec** (`openspec/`, `@fission-ai/openspec` 2.1.0): el change lleva propuesta, diseño, specs
   y tareas. Se crea con `/openspec-propose "<idea>"`, se valida con `openspec validate <change>`,
   se implementa con `/openspec-apply-change` y se archiva con `/openspec-archive-change`, que
   actualiza `openspec/specs/`.
2. **Historias de usuario**: la propuesta trae las historias ("Como <rol>, quiero <acción>, para
   <beneficio>") con sus criterios de aceptación. Cada criterio se convierte en un escenario WHEN/THEN
   de la spec. Si no hay historia de usuario, el cambio no sale de la fase de propuesta.
3. **Ingeniería**: el diseño dice qué alternativas se descartaron, qué riesgos hay y dónde queda la
   frontera con `src/sgm/backend_talend/`. Las pruebas se nombran en el diseño, no al final.
4. **Superpowers** (plugin `superpowers@superpowers-marketplace`): `superpowers:brainstorming` si hay
   que diseñar algo nuevo, `superpowers:writing-plans` para las tareas,
   `superpowers:test-driven-development` al implementar, `superpowers:systematic-debugging` ante un
   fallo y `superpowers:verification-before-completion` antes de declarar algo terminado.
5. **Cierre**: la entrada en `PROGRESS.md`, luego `uv run ruff check .` y `uv run python tools/ci.py` en verde, y el hito en
   `PROGRESS.md` y el commit `hito N: <resumen>`. Un change no sustituye al hito.

No se commitean `openspec/changes/` ni `.claude/`/`.agents/` sin que el usuario lo pida.
