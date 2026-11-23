# Diseño

El adaptador examina el esquema del único predecesor. Solo confía en columnas con tipo conocido cuya procedencia sea `catalog`, `file_header` o `derived`. Requiere al menos una clave simple tipada, salida de grupo que conserve el mismo nombre, alias únicos y simples, expresiones enteras `SUM(campo)`, `AVG(campo)` o `MEAN(campo)` sobre columnas numéricas tipadas y salida ordenada como grupos seguidos por agregados.

La operación Qlik recibe nombres de grupo y, por cada agregado, campo, operación y salida. `input_types` conserva los tipos SAS demostrados como metadatos del traductor, no como propiedades documentadas del procesador. La salida parcial mantiene la IR cruda y la evidencia. Cualquier falta de prueba produce `Pending:aggregate` con un motivo específico.

El primer alcance requiere una sola entrada con esquema en el borde inmediato; no intenta inferir tipos a través de operaciones que no transportan un esquema. No modifica lowering ni emite un payload de API. Missing/NULL, precisión y tipo/orden de salida siguen como límites declarados.
