# Tareas

## Pruebas
- [x] Añadir primero casos de forma exacta para Filter, Remove fields, Calculate fields, Join, Union, Sort y Aggregate; confirmar que fallan contra el serializador anterior.
- [x] Probar que literales SAS entre comillas se serializan sin los delimitadores SAS y que comillas duplicadas se desescapan.

## Implementación
- [x] Alinear los nombres de configuración y enums con los `.dfw` proporcionados; mapear DROP sin esquema al componente Qlik Remove fields con estado parcial.
- [x] Conservar la validación del subconjunto y los estados parciales.
- [x] Validar todos los `.dfw` emitidos del corpus con el emulador local y comparar los procesadores presentes con las formas observadas.

## Documentación y cierre
- [x] Actualizar catálogo, `PROGRESS.md` y documentos OpenSpec; ejecutar suite, Ruff y validación OpenSpec estricta.
- [x] Ejecutar CI integral con la suite completa, Ruff, cruces y oráculo del corpus.
