# Design

## Decisiones

1. Añadir un matcher separado y estrecho para exactamente un campo simple seguido por un literal ASCII imprimible no vacío.
2. Emitir `If(IsNull(campo) or Len(Trim(campo)) = 0, literal, campo)`. La condición usa `Trim`, pero la rama de valor devuelve el campo sin recortarlo.
3. Rechazar literales vacíos o con comillas embebidas para evitar inferir escape entre sintaxis SAS y Qlik.
4. Mantener estado parcial por tipo de campo genérico, longitud SAS de salida y semántica empty/NULL no ejecutada en Qlik.
5. No añadir dependencias ni alterar el adaptador `.dfw` o el backend Talend.

## Evidencia

- SAS LEFUNCTIONSREF, `COALESCEC Function`, índice p. 561 y texto pp. 561–562: devuelve el primer argumento no missing; cadena vacía o todo espacios es missing.
- Qlik `Calculate fields` admite `If`, `IsNull`, `Len` y `Trim` en expresiones de carga.

## Ingeniería

Se reutiliza la ruta de expresiones existente, sin parser nuevo. Se descarta aceptar comillas embebidas porque exigiría una regla de escape SAS/Qlik no necesaria para el caso observado. No se modifica `src/sgm/backend_talend/`.

## Pruebas

TDD para el caso documentado y límites de literal vacíos/comillas. Diferencial de los 388 casos del corpus y validación completa con `uv run python tools/ci.py`.
