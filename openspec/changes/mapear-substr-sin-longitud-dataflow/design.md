# Design

## Decisión

Ampliar el matcher existente de `SUBSTR` para aceptar una posición literal positiva y una longitud opcional. Cuando se omite la longitud, emitir `Mid([campo], posición)`; el patrón `SUBSTRN` solo se conserva con longitud explícita.

## Evidencia

SAS LEFUNCTIONSREF pp. 1554–1555 (texto local `docs/referencia/sas/lefunctionsref.txt`) indica que `SUBSTR` sin longitud extrae el resto de la expresión; la función tiene restricción SBCS. Qlik documenta la misma conducta de `Mid` cuando se omite `count` y enumera `Mid` entre las funciones de `Calculate fields`.

## Límites

No se infieren tipos, charset de la fuente, tratamiento de blancos finales ni equivalencia de missing/NULL. El resultado queda parcial y conserva la asignación SAS original. Posiciones dinámicas/no positivas, fuente compuesta y `SUBSTRN` sin longitud permanecen pendientes.

## Verificación

Probar primero que la forma nueva falla, luego validar la expresión, estado parcial, trazabilidad, límites existentes y serialización diferencial de los 388 casos.
