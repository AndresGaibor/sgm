# Design

## Contexto

El módulo `qlik_dataflow_basic.py` reunía el reconocimiento y renderizado de muchas expresiones; el cambio de fechas excedería el límite de tamaño recomendado para archivos. El intérprete SAS contiene `_dias_30_360`, que ordena las fechas y aplica fin de febrero y días 31 antes de calcular años, meses y días sobre base 360. El mapeo actual usa campos simples y el serial Qlik requiere sumar el offset SAS→Qlik para inspeccionar calendario.

## Decisiones

1. Separar el renderizado en `qlik_dataflow_dates.py` y `qlik_dataflow_expressions.py`; `qlik_dataflow_basic.py` conserva la construcción de nodos y delega la clasificación de familias.
2. Aceptar solo funciones completas `DATDIF/YRDIF(campo_simple, campo_simple, literal_30/360)` sin distinguir mayúsculas del nombre ni de la base.
3. Expresar explícitamente las mismas reglas del intérprete: intercambio de fechas invertidas con signo, ajuste del último día de febrero, conversión de día 31 y fórmula `(año*360 + mes*30 + día)`.
4. Dividir YRDIF por 360 después de calcular DATDIF 30/360. Otras bases y argumentos permanecen pendientes.
5. Marcar ambos nodos parciales: no se conoce el tipo real de entrada ni se ha validado el tratamiento de missing/NULL o el resultado ejecutado en Qlik.

## Ingeniería

Se reutiliza el intérprete existente como fuente local de reglas y la serialización `.dfw` ya implementada; no se agrega dependencia. La alternativa de mantener las reglas en el módulo básico se descarta porque ese archivo ya supera 300 líneas. No se usa `src/sgm/backend_talend/`: la salida es el grafo y el `.dfw` local de Qlik DataFlow; los Jobs Talend quedan fuera del alcance.

Riesgo: la expresión usa funciones Qlik `MonthEnd`, `Month`, `Day`, `Year` e `If`; su presencia documentada en campos calculados no demuestra ejecución ni tipos en el tenant. Se conserva estado parcial hasta validación externa.

## Pruebas

- Prueba unitaria primero en RED para las dos formas 30/360 y rechazos de bases/argumentos fuera del subconjunto.
- Prueba del adaptador local `.dfw` para confirmar `Calculate fields` y la expresión generada.
- Comparación diferencial de los mismos 388 casos, revisión de cero regresiones, `uv run pytest -q`, `uv run ruff check .` y `uv run python tools/ci.py`.
