# Design

## Contexto

SAS define ACT/ACT como `n365/365 + n366/366`, donde cada contador representa días de ese tipo de año dentro del intervalo. El intérprete existente recorre años naturales y calcula esa suma. Qlik permite `Year`, `MakeDate`, `Floor`, `If` y aritmética en expresiones de campos calculados.

## Decisiones

1. Aceptar únicamente `YRDIF(campo_simple, campo_simple, 'ACT/ACT')` con tres argumentos explícitos.
2. Normalizar el orden de fechas con `If` y signo; calcular días de años bisiestos mediante segmentos de inicio/fin y conteo gregoriano de los años intermedios.
3. Convertir los seriales SAS a Qlik con el offset 21916 para extraer los años y restarlo al volver a seriales SAS cuando aplique.
4. Mantener el nodo parcial por tipos, fechas seriales, missing/NULL y falta de ejecución en tenant; `AGE`, base omitida/dinámica y argumentos compuestos siguen pendientes.
5. No añadir campos auxiliares al grafo: todo el cálculo queda en una expresión única del campo destino.

## Ingeniería

Se reutiliza el módulo de renderizado de fechas creado en Hito 348; no se crea una dependencia ni se modifica `src/sgm/backend_talend/`. Se descarta `días/365` por no reproducir ACT/ACT; tampoco existe evidencia oficial de una función Qlik única que replique el convenio SAS. Riesgos: tamaño de la expresión, rango/calendario de entrada, precisión numérica y comportamiento real de `Calculate fields`; se mantienen visibles en el estado parcial.

## Pruebas

Primero pruebas RED para los vectores de 24 años y cruce 2023–2024, fecha invertida y rechazos. Luego test `.dfw`; comparar los 388 casos para asegurar que solo entre el vector ACT/ACT nuevo y no haya regresiones; finalizar con Ruff, pytest y `tools/ci.py`.
