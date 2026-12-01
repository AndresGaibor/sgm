# Proposal

## Historias de usuario

### Como persona que migra programas SAS a Qlik DataFlow, quiero traducir `COALESCEC` sobre campos de texto simples, para conservar el primer valor no vacío en el orden del programa.

- `COALESCEC` de dos o tres campos se convierte en una expresión de `Calculate fields` que identifica NULL, cadena vacía y contenido de solo espacios.
- Se conserva el primer argumento no missing, sin recortarlo.
- Si todos los argumentos son missing, el resultado es una cadena vacía.
- Literales, expresiones compuestas, un solo argumento y más de tres argumentos siguen pendientes.
- El nodo queda parcial mientras no se confirme tipo y longitud de salida en Qlik real.

## Why

La auditoría de corpus detectó dos casos L4 pendientes con dos y tres campos de tipo texto declarado en el `INPUT`. SAS documenta que `COALESCEC` devuelve el primer argumento no missing y que missing incluye cadena vacía y caracteres en blanco. Qlik permite `If`, `IsNull`, `Len` y `Trim` en campos calculados, lo que permite comprobar missing sin modificar el valor seleccionado.

## What Changes

- Mapear exactamente dos o tres identificadores simples con una selección Qlik anidada.
- Mantener pendientes formas fuera de ese subconjunto y documentar tipo/longitud como límites.
- No emitir un `.dfw` importable ni conectarse al tenant; Talend queda fuera.

## Acceptance

- Dos y tres campos producen el primer valor no NULL, no vacío y no compuesto solo por espacios.
- La selección devuelve el campo original elegido, sin aplicarle `Trim`.
- Formas fuera del alcance permanecen `Pending:derive`.

## Capacidades

- `qlik-dataflow-derive-coalescec`: cubre la historia de selección de texto no missing.
