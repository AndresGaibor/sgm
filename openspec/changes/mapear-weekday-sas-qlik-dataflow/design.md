# Design

## Decisión

Para un serial SAS numérico, Qlik requiere el ajuste de época `+21916`. `WeekDay(..., 6)` fija domingo como día 0 y entrega valores numéricos 0–6; sumar uno reproduce la numeración SAS 1–7.

## Evidencia

SAS LEFUNCTIONSREF p. 1724 define `WEEKDAY(date)` como domingo=1 a sábado=7. Qlik documenta el serial desde 1899-12-30, `WeekDay` como dual con valor numérico 0–6 según `first_week_day`, el parámetro 6 para domingo y la función en `Calculate fields`.

## Límites

Se traduce solo un identificador. La columna debe contener seriales numéricos de fecha SAS, no cadenas ni fechas ya convertidas al epoch Qlik. Se conserva estado parcial por tipo de entrada, missing/NULL, interpretación del conector y falta de ejecución real en Qlik DataFlow. Expresiones compuestas/anidadas permanecen pendientes.

## Verificación

Prueba RED del candidato, vector del corpus con seriales 0 y 23435, medición diferencial en los 388 casos, y suite/ruff/CI integral.
