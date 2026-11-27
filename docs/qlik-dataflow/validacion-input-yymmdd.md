# Batería para validar `INPUT YYMMDD10.` en Qlik DataFlow

**Estado:** preparada para ejecutar por el responsable del validador con acceso al tenant. No ejecutada en Qlik.

## Objetivo

Determinar si una expresión de `Calculate fields` conserva los valores SAS de `INPUT(raw, YYMMDD10.)`, incluidos los separadores que SAS admite y el año de dos dígitos dependiente de `YEARCUTOFF`.

## Candidato para probar, no aprobado

Qlik `Date#` interpreta texto con una máscara y devuelve un valor dual. El serial Qlik cuenta días desde 1899-12-30; SAS cuenta desde 1960-01-01. El traductor usa la diferencia de 21.916 días para normalizar seriales. Probar en `Calculate fields` las expresiones por máscara indicadas en la tabla:

```qlik
Date#([raw], 'YYYY-MM-DD') - 21916
```

No usar esta expresión para todos los formatos sin probar cada fila. Es un candidato de validación, no un mapeo ya habilitado.

## Casos

| ID | `raw` | Expresión Qlik candidata | Esperado SAS | Qué comprueba |
|---|---|---|---:|---|
| `ymd-01` | `2026-09-28` | `Date#([raw], 'YYYY-MM-DD') - 21916` | 24377 | Separador guion y año de cuatro dígitos |
| `ymd-02` | `2026/09/28` | `Date#([raw], 'YYYY/MM/DD') - 21916` | 24377 | Separador barra |
| `ymd-03` | `2026.09.28` | `Date#([raw], 'YYYY.MM.DD') - 21916` | 24377 | Separador punto |
| `ymd-04` | `2026 09 28` | `Date#([raw], 'YYYY MM DD') - 21916` | 24377 | Separadores en blanco |
| `ymd-05` | `20260928` | `Date#([raw], 'YYYYMMDD') - 21916` | 24377 | Sin separadores, usando el informat ancho 10 |
| `ymd-06` | `26-09-28` | `Date#([raw], 'YY-MM-DD') - 21916` | Depende de `YEARCUTOFF` | Comparar la ventana de 100 años de SAS y la interpretación Qlik |
| `ymd-07` | `2023-02-29` | `Date#([raw], 'YYYY-MM-DD') - 21916` | missing | Día inválido |
| `ymd-08` | `2026-13-01` | `Date#([raw], 'YYYY-MM-DD') - 21916` | missing | Mes inválido |
| `ymd-09` | `2026-X9-28` | Registrar error/resultado | missing (registrar el diagnóstico SAS) | Asegurar que un separador alfabético no se normalice como una fecha válida |

Los esperados `24377` para 2026-09-28 y las reglas del informat se apoyan en el corpus y en SAS LEFORINFORREF. El validador debe registrar el `YEARCUTOFF` efectivo; no asumir el valor por omisión.

## Salida necesaria

Para cada ID, devolver el valor numérico del campo calculado, NULL/missing o error, validez del procesador y expresión exacta ejecutada. Para `ymd-06`, incluir el año calendario que produjo Qlik y el `YEARCUTOFF` usado por SAS.

La batería solo demuestra esos valores y máscaras. Antes de emitir un mapeo general para `YYMMDD10.`, hay que demostrar que la traducción conserva las otras separaciones admitidas por SAS, los blancos que caben en el ancho, datos inválidos y la regla de siglo. Una validez estructural local no sustituye esta prueba semántica.

## Referencias

- SAS [informat `YYMMDDw.`](https://support.sas.com/documentation/cdl/en/leforinforref/64790/HTML/default/n18uyqeusnl0fxn1d9pvhm49j4za.htm).
- Qlik [Date# y funciones permitidas en campos calculados](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/LoadData/add-calculated-field.htm).
- Qlik [Date#](https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/InterpretationFunctions/date_hash.htm).
- El desplazamiento entre seriales es el ya usado por el candidato `INTNX` del traductor (`_SAS_DATE_SERIAL_OFFSET = 21916`); esta batería lo vuelve a comprobar y no lo presenta como validado en tenant.
