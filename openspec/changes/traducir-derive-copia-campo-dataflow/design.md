# Design

## Decisiones

1. El adaptador solo acepta identificadores simples ASCII para el campo destino y la expresión fuente; genera el acceso Qlik `[campo]`.
2. Una asignación ocupa un nodo `Calculate fields`. Esto permite que una siguiente asignación del DATA step consuma el campo recién calculado, algo que Qlik no permite dentro de la misma instancia del procesador.
3. El estado es siempre `parcial`: no se conoce el esquema de entrada para descartar colisiones y tampoco se han validado todos los tipos ni valores missing/null.
4. Una expresión no reconocida, una autoasignación, `declared`, `estado`, un modo distinto de `agrega` o parámetros de asignación desconocidos permanecen en `Pending:derive` con parámetros SAS conservados.
5. No se reutiliza el traductor Talend: su salida Java no es una expresión de Qlik.

## Evidencia

- SAS `LESTMTSREF`, p. 44: una sentencia de asignación evalúa una expresión y almacena el resultado en una variable; el lado derecho puede usar la misma variable, por lo que las autoasignaciones no se tratan como creación de campo.
- Qlik Cloud Analytics, `Calculate fields processor`: crea campos con expresiones de script, procesa cada fila y no permite referenciar un campo nuevo en otra asignación del mismo procesador.

## Pruebas

- Compilar DATA steps con copias secuenciales, aritmética, una cadena fused con rename/select y autoasignación.
- Verificar nodos, parámetros Qlik lógicos, estado, motivos y orden de enlaces.
- Ejecutar `uv run python -m pytest -q tests/unit/test_qlik_dataflow.py`, `uv run ruff check .` y `uv run python tools/ci.py`.
