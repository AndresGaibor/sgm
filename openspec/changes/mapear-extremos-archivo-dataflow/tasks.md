# Tareas

## Pruebas
- [x] Añadir pruebas de `read_file`/`write_file` como extremos pendientes.
- [x] Comprobar el flujo importación → lectura interna → filtro → exportación y que el `.dfw` no exponga rutas locales.
- [x] Confirmar aceptación estructural en el validador local `dfw.validate()`.

## Implementación
- [x] Mapear extremos de archivo a `Source`/`Target` pendientes conservando parámetros en el grafo lógico.
- [x] Colapsar referencias internas `read` y conectar directamente los nodos emitidos.
- [x] Separar mapeos básicos del adaptador para mantener los módulos bajo 300 líneas.

## Documentación y cierre
- [x] Actualizar catálogo de equivalencias y métricas del corpus.
- [x] Ejecutar suite, Ruff, CI integral y validación OpenSpec; registrar resultados y crear commit local Hito 311.
