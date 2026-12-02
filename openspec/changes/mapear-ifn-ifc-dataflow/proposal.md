# Proposal

## Why

`IFN` y `IFC` aparecen como expresiones pendientes en cuatro casos del corpus. Un mapeo explícito de sus ramas permite traducir esos casos sin ocultar la diferencia de missing que aún depende del conector.

## What Changes

- Traducir formas de `IFN`/`IFC` con tres o cuatro argumentos, todos identificadores simples, a expresiones Qlik `If`/`IsNull`.
- Mantener argumentos compuestos y configuraciones incompatibles como `Pending:derive`.
- Registrar los límites de tipos, missing/NULL y longitudes de texto como estado parcial.

## Historias de usuario

- Como usuario del traductor, quiero convertir las formas simples de `IFN`/`IFC`, para obtener más nodos `Calculate fields` sin perder su rama de missing.
  - Criterio: tres argumentos eligen true/false y tratan missing como SAS; cuatro argumentos eligen la rama explícita de missing.
  - Criterio: solo identificadores simples son admitidos; las demás formas quedan pendientes.
  - Criterio: el nodo conserva estado parcial e informa que el conector y tipos requieren validación.

## Capabilities

### New Capabilities
- `sas-to-qlik-dataflow`: la historia anterior añade expresiones `IFN`/`IFC` acotadas al traductor.

### Modified Capabilities
- Ninguna.

## Impact

Se afectan el mapeo básico de derive, sus pruebas, el catálogo de equivalencias y `PROGRESS.md`. No se agregan dependencias ni se conecta el traductor al tenant.
