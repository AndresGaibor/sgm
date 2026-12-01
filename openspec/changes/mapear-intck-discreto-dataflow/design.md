# Design

## Context

SAS `INTCK` sin cuarto argumento usa el método discreto, que cuenta fronteras de calendario. El corpus contiene un vector por día, semana, mes y año. Qlik permite aritmética sobre seriales de fecha; `WeekStart` acepta domingo explícito, y `Month`/`Year` exponen partes de fecha utilizables en campos calculados.

## Goals / Non-Goals

**Goals:** admitir únicamente los cuatro intervalos observados, método por omisión y dos campos simples.

**Non-Goals:** método continuo, cuarto argumento explícito, `qtr`, `week.2`, intervalos datetime, múltiples/desplazados o argumentos compuestos.

## Decisions

- `day`: restar los seriales SAS; la diferencia de origen se cancela.
- `week`: convertir cada serial con el offset `21916`, tomar `WeekStart(..., 0, 6)` y restar inicios de semana dividido entre 7. Qlik define 6 como domingo.
- `month`: calcular el delta de año por 12 más el delta del componente numérico de mes.
- `year`: restar el año de calendario tras convertir cada serial a Qlik.
- Mantener estado parcial; las expresiones asumen fechas/seriales numéricos en días y falta validar missing/NULL y ejecución real.

## Risks / Trade-offs

- Textos de fecha, timestamps o fracciones pueden tener interpretación distinta → notas de límites y aceptación solo de nombres simples.
- El cambio no prueba semántica de Qlik DataFlow en tenant → no elevar de parcial.

## Pruebas

Las pruebas unitarias cubren las cuatro expresiones y formas fuera del alcance; una prueba adicional verifica la serialización local del cálculo semanal. La comparación diferencial debe ganar los cuatro vectores sin regresiones.
