# Design

## Decisión

Reusar el mapeo existente de funciones de texto de un solo campo y emitir Qlik `Capitalize([campo])` para `PROPCASE(campo_simple)`. El nodo permanece parcial y conserva la asignación fuente, evidencia SAS y notas sobre delimitadores, locale, charset y missing/NULL.

## Límites

No se aceptan delimitadores explícitos ni argumentos compuestos/anidados. La semántica concreta de límites de palabra de Qlik no está detallada con la misma lista que SAS, por lo que el candidato no se declara completo.

## Verificación

TDD para el patrón simple, rechazos fuera de alcance y serialización `.dfw`; medir el corpus de 388 casos; ejecutar OpenSpec estricto y CI integral.
