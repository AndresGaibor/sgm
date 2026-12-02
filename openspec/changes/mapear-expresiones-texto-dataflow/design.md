# Design

## Decisiones

- `LENGTH` emite `If(IsNull(x) or Len(RTrim(x)) = 0, 1, Len(RTrim(x)))`; `LENGTHN` emite `If(IsNull(x), 0, Len(RTrim(x)))`.
- `IN` compara `Match(RTrim(x), literales) > 0`; `NOT IN` trata NULL como valor missing SAS verdadero y compara `Match(...) = 0`.
- Se conservan estados parciales: SAS cuenta bytes, no caracteres, y faltan validar tipo, charset, missing/NULL y ejecución real.

## Límites

Solo campos simples; no se acepta `LENGTHC`, `IN` numérico, subconsulta, lista vacía o más de cinco valores, ni literales no ASCII/escapados.

## Verificación

TDD de ambas familias y rechazos; medición local del corpus 388; OpenSpec estricto y CI integral.
