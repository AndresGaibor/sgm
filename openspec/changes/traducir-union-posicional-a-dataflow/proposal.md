# Traducir UNION SQL acotado a DataFlow

## Problema

El adaptador conserva todos los operadores `union` como pendientes. SAS PROC SQL combina columnas por posición; Qlik DataFlow Union concatena por campos y añade con NULL los campos ausentes. Una conversión sin comprobar nombres y orden puede cambiar valores de columna.

## Cambio propuesto

Traducir `UNION` y `UNION ALL` solo cuando todas las ramas declaren el mismo conjunto de nombres simples, únicos y en el mismo orden. Pasar la política de duplicados al parámetro lógico de Qlik y conservar el orden de ramas, la IR SAS y la evidencia. El candidato queda parcial mientras tipos y semántica de deduplicación se validan en DataFlow.

## Fuera de alcance

`SELECT *`, proyecciones distintas o calculadas sin alias demostrado, `OUTER UNION`, `EXCEPT`, `INTERSECT`, `SET` de DATA step, generación de `.dfw` y llamadas al tenant.
