# Expandir pasos SAS fusionados a DataFlow

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert linear `map` steps `select` and `rename` into ordered DataFlow `Select fields` nodes.

**Architecture:** Keep the shared IR unchanged. Expand linear `map.steps` inside the Qlik adapter, generate deterministic IDs, chain internal nodes, and reconnect outer edges to the first/last emitted node. Leave branch maps and unsupported steps visibly pending.

**Tech Stack:** Python standard library, existing SGM IR, pytest.

**Spec:** `openspec/changes/traducir-map-select-rename-a-dataflow/specs/qlik-dataflow-mapping/spec.md`; design: `openspec/changes/traducir-map-select-rename-a-dataflow/design.md`.

## Global Constraints

- Do not modify `main`, the Talend branch, or the old repository.
- Do not call Qlik APIs, create `.dfw` files, or change the tenant validator.
- Preserve unsupported operations and never invent fields or equivalence.
- No new dependencies; no `Operator.component` use.

## Review Focus

- `select drop` without input schema must remain pending.
- `map.branches` cannot be flattened into a linear sequence.
- External dataset labels must survive endpoint rewiring.
- The input IR must remain unchanged.

---

### Task 1: Tests and mapper

**Files:**
- Modify: `tests/unit/test_qlik_dataflow.py`
- Modify: `src/sgm/qlik_dataflow.py`

**Interfaces:**
- Input: `Graph` with `map.params["steps"]` from the existing flow fusion pass.
- Output: `DataFlowGraph` with one node per step and remapped edges.

- [x] **Step 1: Add failing tests** for a compiled `RENAME` + `KEEP` DATA step, unknown internal step, drop without schema, branches, and IR immutability.
- [x] **Step 2: Run the focused unit test** and confirm failures expose the current single `Pending:map` behavior.
- [x] **Step 3: Expand linear steps** with deterministic IDs; preserve params/evidence, map `select`/`rename`, leave others pending, and remap edges.
- [x] **Step 4: Run focused tests and Ruff** and confirm they pass.

### Task 2: Documentation and hito

**Files:**
- Modify: `docs/qlik-dataflow/catalogo-equivalencias-sas-dataflow.md`
- Modify: `PROGRESS.md`

- [x] **Step 1: Record the `map` expansion behavior and Hito 298**, including final test counts and the pending limits.

### Task 3: Validation and local commit

- [ ] **Step 1: Run `uv run ruff check .` and `uv run python tools/ci.py`** on the final tree.
- [ ] **Step 2: Confirm `uv run python tools/validacion.py estado` permits the commit and commit as `hito 298: traducir select y rename a DataFlow`**. Do not push.
