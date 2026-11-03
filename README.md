# sgm

`sgm` compila programas SAS a una guía de migración para Talend Studio 8.0.1. Lee el código SAS, lo
convierte en un plan de operadores Talend y escribe una guía en Markdown para revisión humana. No
ejecuta nada contra bases de datos, no se conecta a Talend y no genera Jobs: la construcción del Job
se hace a mano siguiendo la guía.

## Instalación

Requiere Python 3.12 o superior y [uv](https://docs.astral.sh/uv/).

```powershell
uv sync
```

Las dependencias de ejecución son `networkx`, `typer`, `pyyaml`, `sqlglot` y `jsonschema`. Las de
desarrollo son `pytest`, `pytest-xdist` y `ruff`.

## Comandos

El punto de entrada es `sgm` (también `uv run python -m sgm.cli`). Ejecutar `uv run sgm --help` lista
los grupos; cada uno tiene su ayuda con `--help`.

| Comando | Para qué |
| --- | --- |
| `sgm compile <fuente>` | Escribe `<programa>.guide.md` y `<programa>.plan.json` por cada programa. Opciones: `--out` (por defecto `out`), `--workers`, `--no-cache`. |
| `sgm metrics <fuente>` | Imprime las métricas y guarda `metrics.json` y `diagnostico.md` en `--out`. Con `--check` falla si una métrica empeora frente a `metrics/baseline.json`. |
| `sgm lineage <fuente>` | Propone oleadas de ejecución según las tablas permanentes que escribe y lee cada programa. |
| `sgm explain <archivo.sas>:<línea>` | Operadores, pasadas, huecos y notas de una línea. |
| `sgm intake <carpeta-zip-o-archivo>` | Importa un lote a `corpus/inbox`: pasa a UTF-8, redacta secretos y compila. |
| `sgm decisions pendientes <fuente>` | Decisiones pendientes agrupadas por firma. |
| `sgm decisions list` | Decisiones guardadas. |
| `sgm decisions set <firma> <opción>` | Guarda una decisión por firma y alcance (`--scope`, `--ref`, `--reason`). |
| `sgm gaps list` | Huecos ordenados, con dueño, arreglo y comando sugerido (`--top`, `--owner`, `--file`). |
| `sgm env import-describe <archivo> --schema <esquema>` | Escribe `env/schemas/<esquema>.json` desde la salida de DESCRIBE de Impala. |
| `sgm case new --from-gap <firma> --fuente <ruta>` | Crea `tests/cases/<firma>/` con el fragmento anonimizado del hueco. |
| `sgm rules new <tipo> --from-gap <firma>` | Crea una regla prellenada (estado `parcial`) y apunta a su caso. |
| `sgm rules validate` | Valida reglas, casos y configuración. Sale con código 1 si hay errores. |

Las decisiones se guardan en `~/.sgm/sgm.sqlite`; la variable `SGM_DB` cambia esa ruta.

La capa de hechos (`facts`, con `mapa`) está en la rama principal y todavía no está en esta rama.

## Qué produce

- **Guía** (`*.guide.md`): para cada programa, los joblets, los componentes Talend con su regla,
  confianza y líneas de origen, y los pendientes con dueño y cómo se cierran.
- **Plan** (`*.plan.json`): los mismos operadores en formato de datos, para revisión y pruebas.
- **Métricas y diagnóstico** (`metrics.json`, `diagnostico.md`): cifras del lote y el trinquete.
- **Huecos**: lo que no se entendió queda con firma, motivo y dueño. Nunca se adivina.

## Principios

- **Nada se cae.** Cualquier archivo SAS se compila; un paso que no se lee queda como pendiente.
- **Nada se pierde.** Cada línea aparece en la evidencia de un componente, en un pendiente con su
  motivo o en un hueco.
- **Nada se inventa.** Si el SAS no demuestra un tipo, una columna o una equivalencia, queda como
  pendiente con su motivo.
- **Nada retrocede.** Las métricas tienen un trinquete: un cambio que las empeora no entra.
- **Reglas por estructura.** Las reglas se escriben según la forma y el comportamiento del código, no
  según nombres de programas.
- **Sin secretos.** `intake` redacta las credenciales antes de guardar el lote y cuenta las líneas
  redactadas. Ninguna contraseña en claro se escribe en el repositorio.
- **Sin bases ni API.** Los esquemas salen de archivos JSON locales en `env/`.

## Desarrollo

```powershell
uv run pytest -q
uv run ruff check .
```

Un cambio solo entra con las dos cosas en verde. `PROGRESS.md` registra cada hito, sus pruebas,
métricas, bloqueos y decisiones.

## Documentación

- `docs/plan-sgm-v2/`: plan del equipo, fases, contratos y calidad.
- `docs/conventions.md`: convenciones de los Jobs generados.
- `docs/automatizacion/`: flujo de automatización de punta a punta.
  - [01-automatizacion.md](docs/automatizacion/01-automatizacion.md)
  - [02-mapa-de-flujo.md](docs/automatizacion/02-mapa-de-flujo.md)
  - [03-plan-produccion.md](docs/automatizacion/03-plan-produccion.md)
  - [04-runbook.md](docs/automatizacion/04-runbook.md): pasos para incorporar un programa nuevo.
  - [05-validacion-extremo-a-extremo.md](docs/automatizacion/05-validacion-extremo-a-extremo.md)
  - [06-brecha-con-diseno.md](docs/automatizacion/06-brecha-con-diseno.md)
