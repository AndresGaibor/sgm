# Mapeo de `SELECT DISTINCT` a DataFlow

## ADDED Requirements

### Requirement: Proyectar columnas explícitas distintas
The translator MUST emit `Select fields` with the explicit names and `Distinct` enabled when the IR demonstrates `SELECT DISTINCT` of simple, unique, unaliased columns over one input.

#### Escenario: Columnas simples explícitas
- DADO un PROC SQL con `SELECT DISTINCT id, label` desde una entrada
- CUANDO el adaptador mapea la IR
- ENTONCES emite `Select fields` con `mode=keep`, `names=[id, label]` y `distinct=true`
- Y el nodo queda parcial hasta validar la semántica de NULL/missing

### Requirement: Mantener pendientes formas no demostradas
The translator MUST keep deduplication forms outside the demonstrated subset pending.

#### Escenario: Proyección estrella o expresión
- DADO un `SELECT DISTINCT *` o una proyección con expresión
- CUANDO el adaptador mapea la IR
- ENTONCES el `dedup` permanece `Pending:dedup`

#### Escenario: PROC SORT por clave
- DADO `PROC SORT ... NODUPKEY` o `NODUPREC` (con o sin `DUPOUT=`)
- CUANDO el adaptador mapea la IR
- ENTONCES el `dedup` permanece `Pending:dedup`
