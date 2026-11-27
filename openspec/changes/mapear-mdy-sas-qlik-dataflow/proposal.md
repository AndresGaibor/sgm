# Proposal

## Why

Cinco casos del corpus usan `MDY` con mes y día en campos y año literal de cuatro cifras, pero el traductor aún los deja pendientes. Emitir una expresión Qlik candidata aumenta la cobertura estructural sin afirmar equivalencia de missing, valores inválidos ni ejecución en tenant.

## What Changes

- Mapear exclusivamente `MDY(campo_mes, campo_día, año_literal_de_cuatro_cifras)` a `MakeDate(año, [mes], [día]) - 21916` en `Calculate fields`.
- Conservar evidencia y marcar la traducción como parcial, explicitando los límites de tipos, missing/NULL y fechas inválidas.
- Mantener pendientes años de dos o tres cifras, años dinámicos y argumentos no simples.
- Medir la diferencia de serialización en los 388 casos del corpus.

## Historias de usuario

### Historia: traducir MDY con año explícito

Como usuario del traductor SAS a Qlik DataFlow, quiero convertir la forma de `MDY` con campos simples de mes/día y año de cuatro cifras, para generar un candidato `Calculate fields` que preserve la asignación SAS.

- Criterio: el patrón acotado emite `MakeDate(año, [mes], [día]) - 21916`, conserva la asignación fuente y evidencia y queda parcial.
- Criterio: campos mes/día se reconocen sin distinguir mayúsculas y minúsculas y la salida escapa cada campo con corchetes.
- Criterio: años de dos o tres cifras, dinámicos y argumentos compuestos/anidados permanecen pendientes.
- Criterio: la documentación no declara resueltos missing/NULL, tipos, fechas inválidas ni ejecución real.

## Capabilities

### New Capabilities

- `sas-date-expressions`: cubre la historia de traducción del subconjunto `MDY` con año de cuatro cifras.

### Modified Capabilities

- Ninguna.

## Impact

- Afecta `src/sgm/qlik_dataflow_basic.py`, sus pruebas, el catálogo de equivalencias y `PROGRESS.md`.
- Reutiliza el grafo y serializador actuales; no agrega dependencias, no conecta al tenant y no cambia la frontera de Talend.
