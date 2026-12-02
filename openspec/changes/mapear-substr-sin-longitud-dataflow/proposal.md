# Proposal

## Why

`SUBSTR(campo, posición)` con posición positiva permanece como `Pending:derive`, aunque SAS y Qlik documentan que la longitud omitida devuelve el resto de la cadena. El caso L4 `l4_12_substr_hasta_el_final` queda bloqueado únicamente por esta forma.

## What Changes

- Traducir únicamente `SUBSTR(campo_simple, entero_positivo)` como `Mid([campo], entero_positivo)` en un campo calculado parcial.
- Mantener `SUBSTRN` sin longitud y las posiciones no positivas como pendientes.
- Conservar como límites el charset SBCS, el tipo de campo, los blancos finales y missing/NULL.

## Impact

Se ajustan el conversor de expresiones, sus pruebas, el catálogo SAS→DataFlow y `PROGRESS.md`. No cambia el formato `.dfw`, el backend Talend, la conexión al tenant ni las dependencias.
