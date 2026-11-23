# Adaptador local de DataFlow a `.dfw`

> **For agentic workers:** implementación nativa en esta sesión, siguiendo los pasos secuenciales de este plan.

**Goal:** Escribir un `.dfw` local estructural desde `DataFlowGraph` y validarlo con `dataflow-local` sin tenant.

**Architecture:** Añadir un serializador aislado que emite el sobre DFW y mapea únicamente configuraciones conocidas. Genera IDs y referencias sintéticas deterministas, marca el archivo como local-only y rechaza los nodos que no pueda expresar sin pérdida.

**Tech Stack:** Python estándar, pytest, CLI local existente de `dataflow-local`.

**Spec:** `docs/superpowers/specs/2026-11-23-qlik-dataflow-dfw-adapter-design.md`.

## Global Constraints

- No conectar el traductor al tenant ni emitir llamadas de red.
- No inventar referencias Qlik importables ni omitir operaciones pendientes.
- Mantener código/identificadores en inglés y documentación/comentarios en español.
- Ejecutar `uv run python -m pytest -q` y `uv run ruff check .` antes de cerrar el hito.

## Review Focus

- Aristas a join/union: cada entrada debe usar un handle libre y conservar orden de entrada.
- Grafo con pendientes: debe fallar en vez de omitir nodos.
- Identificadores: repetir la serialización produce el mismo contenido y no colisiona dentro del grafo.
- Source/Target: los marcadores sintéticos deben pasar solo la validación local y quedar claramente no importables.
- Configuración del procesador: nombres o expresiones fuera del subconjunto deben producir error explícito.

---

### Task 1: Fijar el comportamiento con pruebas

**Files:**
- Create: `tests/unit/test_qlik_dataflow_dfw.py`
- Create: `src/sgm/qlik_dataflow_dfw.py`

**Interfaces:** `serialize_local_dfw(graph: DataFlowGraph) -> dict[str, Any]`, `write_local_dfw(graph: DataFlowGraph, path: str | Path) -> Path`.

- [x] Escribir pruebas de una cadena SAS `read → select → write`, incluyendo ID estable, forma `.dfw`, placeholder local-only y conexiones apuntadas a handles reales.
- [x] Ejecutar prueba focal y confirmar RED por módulo/función ausente.
- [x] Implementar sobre DFW mínimo, metadatos Source/Target locales y handles deterministas.
- [x] Verificar GREEN y probar el JSON generado con `dataflow-local` local.

### Task 2: Configurar procesadores conocidos y rechazar pérdida

**Files:**
- Modify: `src/sgm/qlik_dataflow_dfw.py`
- Modify: `tests/unit/test_qlik_dataflow_dfw.py`

- [x] Añadir casos de configuración para Filter simple, Select/rename, Calculate fields, Join, Union, Sort y Aggregate según las formas observadas en los `.dfw`.
- [x] Añadir pruebas para `Pending:*`, expresión Filter fuera del subconjunto y validación de handles.
- [x] Implementar el mapeo mínimo; las entradas sin representación válida deben generar `ValueError` con id y tipo del nodo.
- [x] Ejecutar pruebas focales y la función de validación local sobre ejemplos de la matriz.

### Task 3: Cerrar documentación e hito

**Files:**
- Create: `openspec/changes/emitir-dfw-local-desde-grafo-dataflow/{proposal.md,design.md,tasks.md,specs/...}`
- Modify: `docs/qlik-dataflow/contrato-validador.md`
- Modify: `PROGRESS.md`

- [x] Documentar alcance, matriz de nodos configurables y advertencia no-importable.
- [x] Ejecutar OpenSpec estricto, suite y Ruff.
- [ ] Ejecutar `uv run python tools/ci.py` sobre los archivos staged.
- [ ] Registrar Hito 309 y crear commit local `hito 309: emitir dfw local desde el grafo`.
