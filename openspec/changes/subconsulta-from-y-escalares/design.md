# Diseño

## Context

`sql_tree._source` (`src/sgm/ir/sql_tree.py`) rechaza cualquier origen que no sea `exp.Table` con
`SqlNotSelect("origen que no es una tabla")`. `SelectSpec.base` guarda un `Source` (nombre de tabla y
alias). El lowering (`lower_sql_flow._branch`) encadena operadores sobre `spec.base`.

## Goals / Non-Goals

**Goals:** calcular la subconsulta de `FROM` en el intérprete, sin cambiar el resto de consultas.
**Non-Goals:** emisión verificada en Talend (necesita Studio); subconsultas correlacionadas; `FROM` con
varias subconsultas o con `JOIN` sobre una subconsulta.

## Decisions

- **Nuevo tipo de origen:** `SelectSpec.base` puede ser un `SelectSpec` anidado, marcado con un campo
  `derivada: str` (alias). Así no se rompe el código que espera `Source` para tablas.
- **Paso previo en el lowering:** la subconsulta se lowera a su propia cadena de operadores que
  termina en un operador de salida con nombre temporal. La consulta de fuera lee ese nombre.
- **Intérprete:** se ejecuta la cadena anidada y su resultado se pasa como `tablas[alias]`, igual que
  las subconsultas `IN` ya resueltas en `preparar`.
- **Emisor:** cualquier nodo de origen derivado produce pendiente `P-OPERADOR-SIN-SOPORTE` con el
  motivo «subconsulta en FROM sin verificar en Studio».

## Alternativas descartadas

- Materializar la subconsulta como tabla temporal de la base: cambia el momento de evaluación y
  necesita una base.
- Aplanar la subconsulta dentro de la consulta de fuera: falla con alias repetidos y con `WHERE` de
  dos niveles.

## Riesgos

- El orden de ejecución (ya tratado para `IN` en `interprete_subconsultas_orden`) debe incluir el paso
  anidado. Un error de orden da resultados falsos sin aviso.
- La correlación se detecta por alias. Un alias externo sin calificar no se ve: hay que mantener la
  regla del hito 290m y 291m.

## Pruebas

- Unidad: `tests/unit/test_subconsulta_from.py` con los dos escenarios de la spec.
- Dirigida: `test_interprete_escalares.py`, `test_subconsultas_pendientes.py`, `test_golden.py`.
- Cierre: `uv run python tools/ci.py`.
