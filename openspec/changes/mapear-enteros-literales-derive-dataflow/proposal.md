# Proposal: Mapear enteros literales en derive

El corpus contiene 57 casos con asignaciones `Pending:derive` cuya expresión es un literal entero. SAS DATA step permite asignar cualquier expresión a una variable y Qlik DataFlow admite expresiones en `Calculate fields`. Traducir este subconjunto permite serializar flujos con indicadores y constantes sin inferir esquemas.

## Alcance

- Mapear una expresión que sea únicamente un entero decimal con signo a la misma constante en `Calculate fields`.
- Mapear una asignación condicional solo cuando la condición sea `campo operador entero` (`=`, `<`, `<=`, `>` o `>=`) y ambas ramas sean enteros con signo.
- Mantener estado parcial, asignación SAS fuente y evidencia.
- Dejar decimales, notación científica, literales de texto, missing y expresiones compuestas pendientes.
- No conectar con un tenant ni modificar el adaptador o backend Talend.

## Criterios de aceptación

- `flag=1`, `flag=0` y `value=-4` se traducen como literales numéricos.
- `IF value > 2000 THEN flag=1; ELSE flag=0;` se traduce con `If(...)`.
- La expresión conserva la asignación fuente y continúa parcial.
- Decimal, por ejemplo `1.5`, permanece pendiente.
- La cobertura del corpus se mide sobre los mismos 388 casos.
