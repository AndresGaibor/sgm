# Design

## Decisión

En el conversor de expresiones existente, aceptar solo una cadena completa que coincida con `[+-]?\d+`. Emitir el literal intacto, sin referencias de campo. Para la forma condicional, aceptar solo una comparación entre un campo simple y un entero con operador `=`, `<`, `<=`, `>` o `>=`, con enteros con signo en las ramas. Emitir `If(condición, valor, otherwise)` y registrar el campo de la condición como referencia. El nodo sigue parcial y conserva la asignación fuente; no se infieren declaraciones de tipo ni formatos.

## Evidencia

- SAS LESTMTSREF, `Assignment Statement`, p. 44: la asignación DATA step evalúa `variable=expression` y admite cualquier expresión SAS.
- SAS LESTMTSREF, `IF-THEN/ELSE Statement`, índice p. 132: la condición elige la rama THEN o ELSE.
- Qlik Cloud Analytics DataFlow, `Calculate fields`: crea campos con expresiones Qlik Script; la guía de campos calculados permite combinar campos, funciones y operadores. Los enteros son literales numéricos de esas expresiones.

## Límites

No se extiende a decimales, exponente, literales de texto, missing, ramas no enteras ni condiciones compuestas o distintas del comparador simple. El tipo final de campo y la ejecución real de DataFlow siguen sin validarse en tenant.
