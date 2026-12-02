# Design

## Decisión

Para `FIND` con el modificador aislado `I`, convertir el campo con `Upper` y la literal ASCII a mayúsculas antes de `Index`. Para posición inicial positiva `n`, buscar con `Index(Mid(campo, n), literal)` y, si hay coincidencia, sumar `n-1`; cuando `Index` devuelve 0, conservar 0.

## Evidencia

SAS LEFUNCTIONSREF pp. 787–788 define `FIND`, la opción `I`, la búsqueda de izquierda a derecha, el resultado 0 al no hallar texto y el inicio en `start-position` positivo. Qlik documenta `Index` (posición 1-based y 0 sin coincidencia), `Mid` y `Upper`; las tres funciones están permitidas en `Calculate fields`.

## Límites

Solo campo simple y literal ASCII imprimible no vacío, sin blancos externos. Se permite `I` aislado o una posición inicial positiva, pero no combinarlos. Modificador `T`, búsqueda inversa, posiciones cero/negativas/dinámicas, macros, Unicode y argumentos compuestos quedan pendientes. SAS marca `FIND` como I18N nivel 0/SBCS; tipo, charset y missing/NULL mantienen estado parcial.

## Verificación

Probar el modificador `I`, la posición inicial positiva, los rechazos fuera de alcance y la serialización diferencial de los 388 casos del corpus.
