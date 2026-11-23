# Alinear configuraciones observadas del `.dfw` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Alinear las configuraciones serializadas de los procesadores actuales con las formas observadas en exportaciones `.dfw` reales compartidas por el usuario.

**Architecture:** Mantener el grafo lógico y adaptar sus parámetros solo en `component_for_node`. Conservar el adaptador LOCAL_ONLY, los estados parciales y los placeholders para fuentes/destinos.

**Tech Stack:** Python estándar, pytest, Ruff, emulador local read-only `dataflow-local`.

**Spec:** `docs/superpowers/specs/2026-11-23-qlik-dataflow-observed-dfw-config-design.md`.

## Global Constraints

- No modificar `main` ni la rama Talend.
- No hacer push; el cierre usa un commit local de Hito 312.
- No copiar ni modificar los `.dfw` originales.
- No inventar recursos Qlik ni declarar equivalencia semántica no probada.
- Mantener los módulos de `src/` por debajo de 300 líneas.

## Review Focus

- Literales SAS con comillas: emitir el valor sin delimitadores de sintaxis y respetar comillas escapadas.
- Operadores de filtro: no serializar un operador sin correspondencia observada.
- Join: exponer explícitamente el comportamiento observado sobre llaves, pero mantener semántica de salida parcial.
- Agregados: serializar solo `SUM`/`AVG` admitidos y campos simples demostrados.
- `DROP` sin esquema: emitir `Remove fields` solo para nombres simples únicos y mantener nota de existencia no demostrada.
- Source/Target: evitar incluir rutas o recursos reales en el `.dfw`.

---

### Task 1: Actualizar configuraciones de procesadores observados

**Files:**
- Modify: `src/sgm/qlik_dataflow_dfw_processors.py`
- Test: `tests/unit/test_qlik_dataflow_dfw.py`

**Interfaces:**
- Consumes: nodos lógicos producidos por `map_graph`.
- Produces: configuraciones con claves/tipos observados para los siete procesadores.

- [x] Escribir pruebas primero para Filter, Remove fields, Calculate fields, Join, Union, Sort y Aggregate.
- [x] Ejecutar las pruebas focales y confirmar fallos por forma serializada incorrecta.
- [x] Cambiar el emisor para producir las claves y enums observados, conservando rechazos y validaciones actuales.
- [x] Ejecutar las pruebas focales y validar documentos representativos con `dfw.validate()`.
- [x] Medir el corpus y comprobar la forma de todos los componentes emitidos.
- [x] Actualizar catálogo, OpenSpec y `PROGRESS.md`; ejecutar suite, Ruff y OpenSpec estricto.
- [x] Ejecutar CI integral con la suite completa, Ruff, cruces y oráculo del corpus.
- [ ] Crear commit local `hito 312: alinear configuraciones dfw observadas`.
