# Spec Delta

## ADDED Requirements

### Requirement: Traducir copias simples de campos en Calculate fields

El adaptador SHALL mapear una asignación `derive` cuyo destino y expresión fuente sean identificadores simples distintos a un nodo `Calculate fields`, SHALL representar la expresión fuente como referencia Qlik entre corchetes y SHALL conservar la asignación SAS original.

#### Scenario: Copias secuenciales en DATA step

- **WHEN** se compila `data work.out; set work.in; primero=valor; segundo=primero; run;`
- **THEN** la salida contiene dos nodos `Calculate fields` en ese orden, con expresiones `[valor]` y `[primero]`, ambos parciales, conectados entre la fuente y el destino.

### Requirement: No asumir equivalencia de expresiones SAS generales

El adaptador SHALL conservar como `Pending:derive` las expresiones distintas de un identificador simple, autoasignaciones y asignaciones con atributos o estados no traducidos; SHALL preservar sus parámetros SAS y SHALL explicar que falta un conversor SAS→Qlik.

#### Scenario: Expresión aritmética

- **WHEN** la IR contiene `total = valor + 1`
- **THEN** se conserva un nodo pendiente y el texto SAS no se emite como expresión Qlik.

#### Scenario: Autoasignación

- **WHEN** la IR contiene `valor = valor`
- **THEN** queda pendiente porque `Calculate fields` crea un campo nuevo y no hay evidencia de que reemplace la columna existente.

### Requirement: Preservar el orden de derivaciones fusionadas

El adaptador SHALL expandir las asignaciones `derive` dentro de un `map.steps` lineal en su posición original y SHALL emitir una arista entre cada nodo consecutivo.

#### Scenario: Derivación seguida por renombrado y selección

- **WHEN** el DATA step contiene una copia, `RENAME` y `KEEP` que la pasada fusiona
- **THEN** `Calculate fields` aparece antes de los dos nodos `Select fields` y conserva los enlaces en secuencia.
