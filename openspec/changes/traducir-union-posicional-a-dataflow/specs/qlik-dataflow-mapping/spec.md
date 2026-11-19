# Spec Delta

## ADDED Requirements

### Requirement: Mapear UNION SQL con proyecciones posicionalmente compatibles

El adaptador SHALL representar `UNION` y `UNION ALL` como `Union` cuando cada rama tenga una proyección explícita de nombres simples, únicos e idénticos en el mismo orden. SHALL conservar el orden de ramas, la política de duplicados, los parámetros originales y la evidencia; SHALL marcar el candidato parcial mientras los tipos y la semántica de NULL y duplicación no estén validados en Qlik.

#### Scenario: UNION ALL con columnas alineadas

- **WHEN** dos o más ramas SQL declaran los mismos nombres simples en el mismo orden y usan `UNION ALL`
- **THEN** se produce `Union` parcial con `union_all=true`, columnas ordenadas, entradas ordenadas y enlaces conservados.

#### Scenario: UNION elimina duplicados

- **WHEN** las ramas cumplen la misma condición de alineación y usan `UNION`
- **THEN** se produce `Union` parcial con `union_all=false`.

### Requirement: Mantener pendiente el UNION con alineación no demostrada

El adaptador SHALL conservar `Pending:union` para proyecciones `*`, diferentes nombres u orden, nombres duplicados o no simples, tipos de operador distintos de `UNION`, `OUTER UNION CORR`, y operadores de concatenación que no provengan de estas ramas SQL.

#### Scenario: Columnas alineadas de forma diferente

- **WHEN** las ramas proyectan los mismos nombres en orden distinto o no se dispone de la lista explícita
- **THEN** la operación queda pendiente porque SAS alinea por posición y Qlik Union por campo.
