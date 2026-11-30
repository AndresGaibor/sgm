# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones de campos calculados Qlik DataFlow, conservando evidencia y pendientes cuando el charset o la semántica no están demostrados.

## ADDED Requirements

### Requirement: COMPRESS con clases A y L aisladas
El traductor SHALL emitir `PurgeChar` para `COMPRESS(campo, '', 'a')` y `COMPRESS(campo, '', 'l')` cuando el campo sea simple, con listas ASCII explícitas y estado parcial.

#### Scenario: Eliminar letras ASCII mayúsculas y minúsculas
- **WHEN** una asignación usa `COMPRESS(campo, '', 'a')`
- **THEN** el campo calculado contiene `PurgeChar([campo], 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')`

#### Scenario: Eliminar solo letras ASCII minúsculas
- **WHEN** una asignación usa `COMPRESS(campo, '', 'l')`
- **THEN** el campo calculado contiene `PurgeChar([campo], 'abcdefghijklmnopqrstuvwxyz')`

#### Scenario: Forma fuera del subconjunto ASCII aislado
- **WHEN** la lista no está vacía, se combinan modificadores o el campo es compuesto
- **THEN** la asignación permanece `Pending:derive` con evidencia de origen
