# Design

## Decisiones

1. La entrada candidata debe tener exactamente dos predecesores en el grafo; el orden se conserva como `input_order`.
2. Solo `join_type` inner/left/right/full y pares `keys` con identificadores simples. El adaptador quita el calificador de tabla y genera campos `left_key` / `right_key`, en el orden expresado por la IR.
3. `condition` arbitraria, `modo=merge`, `in_flags`, `cross`, llaves ausentes y joins en posiciones internas no iniciales de un map quedan pendientes.
4. El candidato queda parcial. SAS PROC SQL hace coincidir missing de igual tipo en joins; Qlik documenta el procesador y los tipos, pero no afirma cómo compara llaves NULL. Tampoco se dispone aquí del esquema Qlik para verificar nombres de salida duplicados.
5. `SELECT *` baja a una lista vacía de asignaciones derive después del Join; esa etapa vacía es un paso de identidad en el map y se omite.
6. No se reutilizan mapeos Talend ni se certifica payload `.dfw`.

## Evidencia

- Qlik Cloud Analytics `Join processor`: dos entradas, una salida, inner/left/right/full y una o más parejas de campos llave.
- SAS `SQLPROC`: joins pp. 96–111; p. 102 documenta que PROC SQL trata missing como valores que pueden coincidir en las llaves.

## Pruebas

- Compilar joins SQL de cuatro tipos y verificar nodos, condiciones, orden de entradas y enlaces.
- Comprobar que MERGE, cross y condición arbitraria sigan pendientes.
- Ejecutar prueba dirigida, Ruff y CI integral.
