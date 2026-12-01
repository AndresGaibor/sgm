# Design

## Decisiones

- Reconocer únicamente literales entre comillas simples o dobles con contenido ASCII imprimible, no vacío, sin comillas, `%`, `&` ni espacios exteriores. Emitirlos como literal Qlik entre comillas simples.
- Aceptar `conditional.condition` o uno/dos elementos en `conditional.branches`; cada condición debe ser una comparación `campo operador entero` con `=`, `<`, `<=`, `>` o `>=`, o hasta dos igualdades del mismo campo unidas por OR. En `branches`, se conserva el orden y se anida `If` hasta el `otherwise`.
- Permitir destino declarado `String` solo si todas las cadenas caben en su longitud. Si no hay `LENGTH`, comprobar que las demás ramas no superen la longitud del primer literal asignado, que fija la longitud SAS implícita.
- Conservar la asignación SAS, evidencia y estado parcial.

## Evidencia

- SAS LESTMTSREF, `IF-THEN/ELSE`, p. 132; `SELECT Statement`, pp. 338–340: solo se ejecuta la primera condición WHEN verdadera y OTHERWISE se usa si ninguna coincide.
- SAS LEPG, `Example: Create a SAS Variable Using an Assignment Statement`, p. 139: la primera asignación determina tipo y longitud a partir de la expresión derecha.
- Qlik Cloud Analytics DataFlow admite expresiones Qlik Script en [`Calculate fields`](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/DataFlow/data-flow-processor-calculate-fields.htm); sus [script expressions](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/script-expressions.htm) definen constantes de texto entre comillas simples, y [`If`](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/ConditionalFunctions/if.htm) selecciona la rama según la condición.

## Límites

No se mapean cadenas vacías, escapes, macros, caracteres no ASCII, espacios exteriores, listas mayores de dos valores, AND, comparaciones mixtas, condiciones compuestas ni más de dos ramas. Comparaciones con missing/NULL y ejecución real de Qlik quedan sin validar.
