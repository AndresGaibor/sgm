# Tareas

**Reglas:** sin Studio; `uv run python -m pytest` (no `uv run pytest`); nunca `tests/unit` entero durante
el desarrollo; si un resultado no coincide con el «Esperado», **parar y reportar**.

## 1. Pruebas primero

- [x] 1.1 Crear `tests/unit/test_subconsulta_from.py` con: (a) `SELECT s.id FROM (SELECT id, monto FROM WORK.ventas WHERE monto > 15) s`
  devuelve los `id` con monto > 15; (b) subconsulta con alias externo queda como `NoSoportadoEnInterprete`.
  Esperado al correrla: falla (`P-OPERADOR-SIN-SOPORTE`).

## 2. Lowering y árbol

- [x] 2.1 En `src/sgm/ir/sql_tree.py`, `_source` acepta una subconsulta en `FROM` y devuelve un `SelectSpec` anidado con alias.
- [x] 2.2 En `src/sgm/ir/lower_sql_flow.py`, lowerar la subconsulta anidada como cadena previa. Esperado: el operador de la consulta de fuera lee el nombre temporal.

## 3. Intérprete

- [x] 3.1 Ejecutar la cadena anidada antes de la consulta de fuera y pasar sus filas por el alias. Reutilizar el orden de `interprete_subconsultas_orden`.
- [x] 3.2 Pruebas de 1.1 en verde.

## 4. Emisor

- [x] 4.1 En `src/sgm/talend_item/`, dejar el origen derivado como pendiente `P-OPERADOR-SIN-SOPORTE` con motivo «subconsulta en FROM sin verificar en Studio».
- [x] 4.2 Prueba: un programa con subconsulta en `FROM` no genera componente para ese paso.

## 5. Cierre

- [ ] 5.1 `uv run ruff check .` en verde.
- [ ] 5.2 `openspec validate subconsulta-from-y-escalares` en verde.
- [ ] 5.3 Entrada en `PROGRESS.md` y `uv run python tools/ci.py` en verde.
- [ ] 5.4 Commit `hito N: subconsulta en FROM en el intérprete; pendiente en el emisor`.
