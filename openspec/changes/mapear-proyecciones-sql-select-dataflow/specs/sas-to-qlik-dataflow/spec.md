# Spec Delta

## Purpose

Define la conversión conservadora de proyecciones explícitas de SAS `PROC SQL` a selección de campos en el grafo lógico Qlik DataFlow.

## ADDED Requirements

### Requirement: Translate simple SQL projections

The translator SHALL map a `PROC SQL` projection of unique simple columns with exactly one immediate `read` input to a partial `Select fields` node, preserving the declared column order.

#### Scenario: Proyección de columnas simples
- **WHEN** una operación `derive` de `PROC SQL` proyecta columnas únicas con expresiones de identificador simple sobre una única entrada `read`
- **THEN** el traductor emite `Select fields` en modo `keep`, con los campos en el orden de la proyección y estado parcial.

### Requirement: Preserve simple SQL aliases

The translator SHALL represent each simple SQL alias as an explicit source-to-output field pair and SHALL preserve unaliased field names.

#### Scenario: Proyección con alias
- **WHEN** una proyección válida incluye uno o más alias simples y no crea nombres de salida repetidos
- **THEN** el nodo `Select fields` contiene pares explícitos para los alias y mantiene los demás nombres de campo.

### Requirement: Preserve existing behavior outside the projection subset

The translator SHALL preserve its existing mapping behavior when a SQL projection contains a calculated expression, repeated source or output names, or does not have exactly one immediate `read` input.

#### Scenario: Expresión SQL fuera de la proyección de campos
- **WHEN** una proyección contiene una expresión calculada que ya está admitida por el mapeador de derivaciones
- **THEN** el traductor mantiene el nodo `Calculate fields` existente y no lo convierte a `Select fields`.

#### Scenario: Proyección con entrada o nombres ambiguos
- **WHEN** una proyección contiene nombres repetidos o más de una entrada inmediata
- **THEN** el traductor conserva la ruta de mapeo previa sin emitir `Select fields`.

### Requirement: Preserve non-SQL derivations

The translator SHALL preserve the existing mapping behavior for DATA step derivations and SHALL NOT reinterpret them as SQL projections.

#### Scenario: Asignación DATA step de identidad
- **WHEN** una asignación `a=a` aparece en un `derive` originado en DATA step
- **THEN** el traductor conserva el comportamiento previo de derivación y no la convierte a `Select fields`.
