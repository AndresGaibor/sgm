# Diseño

El lowering SQL compartido no cambia. El adaptador identifica la forma existente de PROC SQL: un `dedup` originado en SQL, precedido por un `derive` cuyas asignaciones son identidades de columnas y cuyos destinos coinciden con todas las claves del dedup. Convierte ese `derive` en `Select fields` para proyectar y el `dedup` en otro `Select fields` con `Distinct` activado.

El adaptador acepta la marca únicamente con una entrada y nombres simples únicos. Conserva los parámetros de origen y la evidencia SAS en el nodo `Select fields`, con estado parcial por la comparación de missing SAS y NULL Qlik aún no validada. Los demás `dedup` siguen en `Pending:dedup`.

No se añade configuración de API ni dependencias.
