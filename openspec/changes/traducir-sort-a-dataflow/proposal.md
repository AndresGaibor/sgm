# Traducir SORT acotado a DataFlow

## Problema

El adaptador deja los operadores `sort` pendientes aunque SAS PROC SORT y SQL ORDER BY declaren claves y direcciones que Qlik DataFlow puede ordenar.

## Cambio propuesto

Emitir el candidato `Sort` cuando hay una entrada, una o más claves simples y una dirección ascendente/descendente válida por clave. Emitir siempre estado parcial mientras no se verifiquen colación, orden de missing y estabilidad.

## Fuera de alcance

`BY _ALL_`, claves no simples, dirección mal formada, entrada múltiple/ausente, equivalencia de orden de valores, deduplicación, generación de `.dfw` y llamadas al tenant.
