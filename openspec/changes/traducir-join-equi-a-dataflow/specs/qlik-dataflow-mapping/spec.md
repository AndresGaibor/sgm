# Spec Delta

## ADDED Requirements

### Requirement: Mapear equijoins de dos entradas a Join

El adaptador SHALL representar un join con exactamente dos entradas, tipo inner/left/right/full y una o más llaves simples de igualdad como `Join`, SHALL conservar el orden de entradas, parámetros SAS y evidencia, y SHALL mantener estado parcial hasta verificar matching de missing/NULL y el esquema de salida.

#### Scenario: Equijoin de PROC SQL

- **WHEN** se compila un join SQL con dos fuentes y condición `izquierda.id=derecha.id`
- **THEN** el grafo contiene un `Join` parcial con los campos `left_key=id`, `right_key=id`, dos entradas ordenadas y conexiones a las fuentes y salida.

### Requirement: Mantener pendientes las formas de join sin equivalencia demostrada

El adaptador SHALL conservar como `Pending:join` DATA step `MERGE`, cross join, condición arbitraria, tipos no admitidos, llaves no simples o joins que no tienen exactamente dos entradas.

#### Scenario: MERGE de DATA step

- **WHEN** el operador de join lleva `modo=merge`, `by` o `in_flags` de DATA step
- **THEN** queda pendiente y mantiene parámetros SAS, porque su semántica fila a fila no se demuestra equivalente al procesador Join.

#### Scenario: Condición no reducida a llaves

- **WHEN** un join contiene un predicado arbitrario o no contiene pares de llaves
- **THEN** queda pendiente sin inferir condiciones Qlik.

### Requirement: Omitir derivación vacía de SELECT * dentro de un map

El adaptador SHALL omitir un paso `derive` con lista de asignaciones vacía dentro de un map lineal, pues no añade transformación de campos.

#### Scenario: Join SQL con SELECT * fusionado

- **WHEN** la IR fusiona un join con el operador vacío de salida de `SELECT *`
- **THEN** la salida DataFlow conserva el nodo Join y no crea un nodo pendiente de derivación vacío.
