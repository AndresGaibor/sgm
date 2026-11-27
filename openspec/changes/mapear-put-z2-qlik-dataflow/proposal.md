# Proposal

## Why

El corpus contiene cuatro asignaciones `PUT(campo, Z2.)` dentro de dos programas, pero el traductor las deja pendientes. Qlik permite formatear un campo numérico con `Num` y una máscara de ceros; la forma candidata permitirá avanzar esos pasos sin afirmar equivalencia de valores extremos o representación dual.

## What Changes

- Mapear exclusivamente `PUT(campo_simple, Z2.)` a `Num([campo], '00')`.
- Mantener la salida parcial y conservar asignación fuente/evidencia.
- Dejar pendientes otros formatos, campos compuestos y otras formas de `PUT`.
- Medir si el mapeo produce nuevos `.dfw` serializables y registrar también asignaciones candidatas aunque no desbloqueen un programa completo.

## Historias de usuario

### Historia: formatear un campo con PUT Z2

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir `PUT` con formato `Z2.` a un campo calculado Qlik con dos posiciones de cero, para representar candidatos de fecha textual sin perder la asignación SAS original.

- Criterio: un identificador simple con formato `Z2.` produce `Num([campo], '00')`, evidencia y estado parcial.
- Criterio: otros anchos/formatos, campos compuestos o argumentos no simples siguen pendientes.
- Criterio: las notas expresan que valor dual, negativos, overflow, missing/NULL y ejecución real no están verificados.

## Capabilities

### New Capabilities

- `sas-numeric-formatting`: cubre candidatos Qlik para formatos numéricos SAS en expresiones `PUT`.

### Modified Capabilities

- Ninguna.

## Impact

- Afecta el reconocedor Qlik, pruebas, catálogo de equivalencias y `PROGRESS.md`.
- Reutiliza `Num` en `Calculate fields`; no agrega dependencias, no accede al tenant ni modifica Talend.
