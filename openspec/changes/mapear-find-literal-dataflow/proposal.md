# Proposal

## Why

El corpus deja pendientes dos llamadas sencillas a `FIND`: una ignora mayúsculas y otra inicia desde la posición 4. SAS documenta ambas opciones; Qlik DataFlow permite `Upper`, `Mid` e `Index` en campos calculados.

## What Changes

- Mapear `FIND(campo_simple, literal_ASCII_no_vacío)` a `Index`.
- Admitir únicamente el modificador aislado `I` o una posición inicial entera positiva; preservar 0 si no hay coincidencia.
- Mantener otras opciones, campos/argumentos compuestos, Unicode y valores inválidos pendientes.

## Impact

Se ajustan el conversor de expresiones, pruebas, catálogo y `PROGRESS.md`. No cambia `.dfw`, el backend Talend, la conexión al tenant ni las dependencias.
