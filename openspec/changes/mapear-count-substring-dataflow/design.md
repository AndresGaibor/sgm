# Design

## Context

El reconocedor de derive ya mapea varias funciones de texto de campo simple. El corpus contiene dos vectores pendientes de `COUNT`: `COUNT(TEXTO,'an')` y `COUNT(TEXTO,'a','i')`. SAS deja indefinido el resultado cuando las coincidencias se solapan y restringe `COUNT` a SBCS salvo datos VARCHAR multibyte.

## Goals / Non-Goals

**Goals:** admitir campo simple, literal ASCII imprimible no vacío y ausencia de modificador o `I` aislado.

**Non-Goals:** decidir resultados de solapamientos, admitir `T`, modificadores variables/combinados, datos no ASCII, argumentos compuestos, missing/NULL o declarar equivalencia total.

## Decisions

- Usar `SubStringCount([campo], literal)` sin modificador; usar `SubStringCount(Upper([campo]), literal.upper())` para `I` aislado y literal ASCII.
- Limitar el reconocedor a argumentos simples; mantener los casos restantes en el mecanismo pendiente existente.
- Mantener el estado parcial porque Qlik no especifica en su referencia el mismo límite de SAS para subcadenas solapadas y porque charset y missing/NULL no están validados.
- No se añade una dependencia ni se modifica el emisor de Talend.

## Risks / Trade-offs

- [SAS deja indefinido el conteo de coincidencias solapadas; Qlik documenta el conteo pero no esta diferencia] → conservar estado parcial y no extender la regla con supuestos sobre los datos.
- [La normalización `Upper` puede depender de charset/localización] → para el modificador `I`, exigir literal ASCII y conservar la advertencia de charset.
- [Missing/NULL y cadenas vacías pueden diferir] → no afirmar equivalencia total; la forma vacía no se acepta.

## Ingeniería

Alternativa: usar `FindOneOf` en un bucle o una expresión regular. Se descarta porque `SubStringCount` representa directamente el conteo y está listado para campos calculados. Se usa el evaluador existente de expresiones; no se crean wrappers ni dependencias. El límite con `src/sgm/backend_talend/` permanece intacto.

## Pruebas

Las pruebas unitarias cubren ambas salidas, estado y evidencia parcial, además de modificadores no admitidos, literal vacío/no ASCII y argumentos compuestos. La comparación diferencial usa los 388 casos y exige que se serialicen `l4_146_vec_count_san` y `l4_147_vec_count_sa_si` sin regresiones. `uv run python tools/ci.py` verifica Ruff, suite, cruces, oráculo y tablero.
