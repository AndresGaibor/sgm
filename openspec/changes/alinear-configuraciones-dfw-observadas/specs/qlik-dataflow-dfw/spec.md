# Configuración local de procesadores DataFlow

## ADDED Requirements

### Requirement: Emitir configuraciones observadas de procesadores
El serializador local DEBE usar las claves y tipos observados para los componentes Filter, Remove fields, Calculate fields, Join, Union, Sort, Aggregate y Select fields. MUST preserve pending/partial status and MUST NOT convert observed shape into a claim of semantic equivalence or tenant importability.

#### Scenario: Filtro con comparación literal
- **GIVEN** un Filter lógico con campo, operador relacional y literal
- **WHEN** se serializa a `.dfw` local
- **THEN** el procesador contiene `columnName`, `function`, `operator`, `compareWith`, `value` y `columnToCompareWith` según la forma observada.

#### Scenario: Cálculo de campo
- **GIVEN** un cálculo lógico admitido
- **WHEN** se serializa a `.dfw` local
- **THEN** cada entrada usa `newColumnName`, `expressionStatement`, `anchorColumn`, `rightOfAnchor` y `fieldReferences`.

#### Scenario: Procesadores con campos o agregación
- **GIVEN** un Join, Union, Sort o Aggregate lógico admitido
- **WHEN** se serializa a `.dfw` local
- **THEN** sus configuraciones usan los nombres observados (`leftKey`, `rightKey`, `unionAll`, `fieldPath`, `sortOrder`, `groupBy`, `fieldPaths`, `outputFieldPath`) y no los nombres internos de la IR.

#### Scenario: DROP explícito sin esquema
- **GIVEN** una operación `select drop` con nombres simples y únicos y sin esquema de entrada
- **WHEN** se mapea y serializa localmente
- **THEN** se emite `field-remover` con selectores `$path_name`, `path` y `selected` según la forma observada
- **AND** la nota conserva que la IR no demuestra la existencia de esos campos en la fuente.

#### Scenario: Componentes todavía parciales
- **GIVEN** un procesador cuyo candidato tiene estado parcial
- **WHEN** se serializa
- **THEN** se conserva su configuración observada y la traducción no se presenta como equivalente, importable ni ejecutada en un tenant.
