# Proposal

## Why

El corpus conserva `INT` numérico y una forma sencilla de `TRANSLATE` como derivaciones pendientes. Hay evidencia para representar ambas en expresiones calculadas Qlik con subconjuntos estrictos y medibles.

## What Changes

- Traducir `INT(campo_simple)` con truncamiento hacia cero y tolerancia SAS de `1E-12`.
- Traducir `TRANSLATE(campo_simple, to, from)` solo con listas ASCII alfabéticas iguales en longitud y sin caracteres compartidos.
- Dejar pendientes los argumentos compuestos, listas de sustitución ambiguas y el resto de formas no cubiertas.

## Historias de usuario

- Como usuario del traductor, quiero que más funciones SAS simples se conviertan a `Calculate fields`, para serializar más programas sin inventar equivalencias.
  - Criterio: `INT` conserva truncamiento hacia cero y el ajuste cercano a enteros documentado por SAS.
  - Criterio: `TRANSLATE` reemplaza caracteres uno a uno sin que una sustitución altere la siguiente.
  - Criterio: formas fuera de los subconjuntos quedan pendientes y los nodos traducidos explican los límites aún no validados.

## Capabilities

### New Capabilities
- `sas-to-qlik-dataflow`: la historia anterior amplía las expresiones SAS traducibles a Qlik DataFlow.

### Modified Capabilities
- Ninguna.

## Impact

Se afectan el conversor de expresiones, sus pruebas, el catálogo de equivalencias y `PROGRESS.md`. Sin dependencias, tenant ni cambios al backend Talend.
