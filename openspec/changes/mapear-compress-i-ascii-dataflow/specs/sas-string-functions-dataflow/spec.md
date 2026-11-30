# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones calculadas Qlik DataFlow, manteniendo pendientes las formas cuya equivalencia no esté demostrada.

## ADDED Requirements

### Requirement: COMPRESS con modificador I y literal ASCII
El traductor SHALL convertir `COMPRESS(campo,literal,'i')` cuando el campo sea simple y la lista sea ASCII imprimible no vacía, expandiendo cada letra a ambos casos para preservar la búsqueda insensible a mayúsculas de SAS en `PurgeChar`.

#### Scenario: Lista ASCII con letras
- **WHEN** una asignación usa `COMPRESS(campo,'a','i')`
- **THEN** el DataFlow contiene `PurgeChar([campo], 'aA')` como campo calculado parcial

#### Scenario: Conservación del caso de caracteres restantes
- **WHEN** el valor de entrada contiene coincidencias en ambos casos y otros caracteres
- **THEN** Qlik elimina las letras listadas en cualquiera de sus casos y mantiene el caso de los caracteres restantes

#### Scenario: Forma fuera del subconjunto
- **WHEN** la lista está vacía/no ASCII, el campo es compuesto o existe otro modificador
- **THEN** la asignación permanece `Pending:derive` con evidencia de origen
