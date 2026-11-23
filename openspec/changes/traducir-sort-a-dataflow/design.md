# Design

## Decisiones

1. Se acepta exactamente una entrada: un predecesor de IR o, para `PROC SORT`, un solo nombre de dataset en `inputs`.
2. `by` debe ser una lista no vacía de identificadores simples distintos; `_ALL_` queda pendiente por requerir el esquema completo.
3. Si la IR omite `descending`, se aplica el default ascendente de SAS. Si lo incluye, debe ser una lista de booleanos del mismo tamaño que `by`.
4. Se emite `Sort` con `fields: [{name, order}]`, orden de claves, `source_params` y estado parcial. Se conservan pendientes colación, posiciones de missing y estabilidad para empates.
5. No se reutilizan mapeos Talend ni se certifica payload `.dfw`.

## Evidencia

- Qlik Cloud Analytics `Sort processor`: un flujo de entrada, uno de salida, campos y orden ascendente/descendente; ordena datos numéricos o de texto.
- SAS `PROC SORT`: `DESCENDING` aplica a las claves que lo siguen; missing numérico precede valores negativos; el orden de caracteres depende de la codificación; `EQUALS`/`NOEQUALS` afecta empates.

## Pruebas

- Compilar PROC SORT y SQL ORDER BY con claves múltiples y ascendente/descendente.
- Verificar que claves no simples, `_ALL_`, dirección inválida y entrada no unitaria sigan pendientes.
- Ejecutar prueba dirigida, Ruff, OpenSpec y CI integral.
