# Design

## Decisión

El reconocedor ya restringe la unidad a un literal numérico decimal no firmado. Validar que su valor exacto sea mayor que cero con `Decimal`, y emitir el `Round` Qlik actual envuelto por `Sign/Fabs`, que conserva el sentido de los empates para valores negativos.

## Límites

No se amplían argumentos compuestos, unidades expresadas con exponentes ni unidades cero/negativas/dinámicas. La traducción permanece parcial: SAS aplica fuzzing cerca de los empates y Qlik advierte limitaciones de precisión de punto flotante. Faltan tipos de entrada, missing/NULL y ejecución en DataFlow.

## Verificación

TDD para `0.11111` y rechazos de cero decimal y notación científica; medir serialización estructural diferencial del corpus de 388 casos; correr CI y OpenSpec estrictos.
