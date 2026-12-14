## Context
Ver propuesta. Frontera: nada toca `src/` ni `src/sgm/backend_talend/`.

## Goals / Non-Goals
- Goals: cierres en segundos; sin dependencias nuevas.
- Non-Goals: testmon (no selecciona con xdist, hito 258m).

## Decisions
- Grafo estático con `ast` (`tools/impacto_grafo.py`), huellas de git (`tools/impacto_huellas.py`), plugin de registro (`tools/pruebas_registro.py`), CLI (`tools/pruebas_incrementales.py`).
- Suite completa cada 24 h o si cambia la sal (decisión del usuario).
- Caché de compilación con clave sobre todo `src/`, `rules/`, `schemas/`, `env/`, `decisiones/`.
- Alternativas descartadas: pytest-testmon; seleccionar por cobertura.

## Risks / Trade-offs
- Dependencias dinámicas no vistas por el grafo: la suite completa de 24 h las atrapa.

## Pruebas
test_impacto_grafo, test_impacto_huellas, test_pruebas_registro, test_pruebas_incrementales, test_tools_ci, test_medir_real, test_support_compilado.
