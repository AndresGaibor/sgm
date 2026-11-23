# Mapeo de agregado tipado a DataFlow

## ADDED Requirements

### Requirement: Mapear agregados numéricos con esquema demostrado
The translator MUST mapear a `Aggregate` solo si una entrada de IR demuestra los tipos de claves y campos numéricos, y la operación es un agregado simple admitido.

#### Scenario: SUM y promedio con grupos tipados
- **GIVEN** un agregado con una entrada tipada, claves simples tipadas y expresiones `SUM`, `AVG` o `MEAN` sobre campos numéricos simples
- **AND** la IR declara las salidas de grupo, alias únicos y orden grupo→agregados
- **WHEN** el adaptador mapea la IR
- **THEN** emite `Aggregate` parcial con claves, operaciones, tipos de entrada, orden, parámetros y evidencia conservados
- **AND** deja indicados los límites de missing/NULL, precisión y tipo/orden final de salida

### Requirement: Mantener pendientes los agregados no demostrados
The translator MUST mantener `Pending:aggregate` cuando falten tipos, entradas o expresiones verificables.

#### Scenario: Tipos ausentes o expresión fuera del subconjunto
- **GIVEN** un agregado sin esquema tipado, una clave/tipo ausente, `COUNT`, una expresión compuesta, una función no admitida o una consulta sin grupo
- **WHEN** el adaptador mapea la IR
- **THEN** conserva los parámetros SAS y la evidencia como `Pending:aggregate`
- **AND** explica el motivo específico del pendiente
