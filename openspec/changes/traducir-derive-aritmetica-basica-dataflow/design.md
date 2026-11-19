# Design

## Decisiones

1. El traductor acepta exactamente una operación binaria `+`, `-` o `*`; cada operando es un identificador SAS simple ASCII o un entero sin signo. Genera `[campo]` para referencias Qlik.
2. No se acepta división porque el resultado para divisor cero no está verificado; tampoco decimales (configuración regional), operadores anidados/paréntesis, exponentes, signos unarios ni funciones.
3. Las operaciones traducidas quedan parciales: la aritmética SAS devuelve missing si falta un operando y Qlik propaga NULL, pero el traductor no conoce aún el tipo de la columna ni la representación de missing usada al cargarla en DataFlow.
4. El destino no puede ser uno de los campos leídos por la expresión, porque `Calculate fields` crea campos nuevos y el esquema no permite confirmar una sobrescritura.
5. Se conserva `source_assignment`; no se reutiliza el conversor Talend ni se declara que el grafo lógico sea un payload Qlik serializable.

## Evidencia

- SAS `LRCON`: operadores `+`, `-`, `*` y `/` pp. 143–144; un missing numérico como operando aritmético produce missing p. 144 y la guía describe propagación p. 128.
- Qlik Cloud Analytics: `Numeric operators` documenta suma, resta y multiplicación; `NULL value handling` documenta propagación de NULL en operadores aritméticos; `Calculate fields` evalúa expresiones de script por fila.

## Pruebas

- Probar suma campo-entero, resta campo-campo y multiplicación campo-entero.
- Confirmar que división, decimal, paréntesis y exponente quedan pendientes y conservan expresión SAS.
- Ejecutar prueba dirigida, Ruff y CI integral.
