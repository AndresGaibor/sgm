# Spec Delta

## Purpose

Define traducciones conservadoras de funciones de texto SAS a expresiones calculadas Qlik DataFlow, manteniendo pendientes las formas cuya equivalencia no esté demostrada.

## ADDED Requirements

### Requirement: Traducción de búsqueda INDEX con literal
El traductor SHALL convertir `INDEX(campo,literal)` solo cuando el campo sea simple y el literal sea una cadena ASCII no vacía, emitiendo búsqueda Qlik desde la izquierda, sensible a mayúsculas y con posiciones que comienzan en 1.

#### Scenario: Primera coincidencia encontrada
- **WHEN** una asignación usa `INDEX(campo,'c')` con argumentos del subconjunto
- **THEN** el DataFlow contiene `Index([campo], 'c')` como campo calculado parcial con evidencia

#### Scenario: Sin coincidencia o distinto uso de mayúsculas
- **WHEN** el literal no aparece o su uso de mayúsculas difiere del texto
- **THEN** la expresión Qlik produce 0, de acuerdo con la semántica documentada del subconjunto

#### Scenario: Argumentos fuera del subconjunto
- **WHEN** la llamada usa campo/literal compuesto, vacío, dinámico o literal no ASCII
- **THEN** la asignación permanece `Pending:derive` con la evidencia de origen
