# Proposal: Mapear ramas condicionales con resultados de texto

El corpus incluye `IF/ELSE IF` y `SELECT/WHEN` con condiciones numéricas simples y resultados de texto constantes. SAS conserva la primera rama verdadera; Qlik `If` anidado expresa ese orden en un campo calculado.

## Alcance

- Mapear asignaciones directas con literal de texto ASCII imprimible, no vacío, sin macros, comillas embebidas ni espacios iniciales/finales.
- Mapear hasta dos ramas condicionales sobre campo y entero, con un `otherwise` literal de texto seguro; también admitir hasta dos igualdades del mismo campo conectadas por OR.
- Aceptar un destino declarado como String solo si caben todos los literales; sin `LENGTH`, comprobar que no superen la longitud implícita del primer valor asignado.
- Mantener estado parcial y evidencia; dejar las demás formas pendientes.

## Aceptación

- Las ramas se emiten como `If` anidados en el orden SAS.
- `l0_07_if_then_else`, `l4_21_select_when_con_otherwise` y `l4_22_select_sin_expresion` se serializan localmente.
- AND, listas mayores de dos valores, comparaciones mixtas, literales con escapes/macros o longitud insuficiente quedan pendientes.
