# Tareas

## Pruebas
- [x] Añadir prueba de integración fallida para SUM/AVG/MEAN cuando esquema y campos tienen tipos declarados.
- [x] Comprobar que tipos ausentes, COUNT, expresión compuesta, clave/campo no tipado, orden distinto y agregado escalar quedan pendientes.

## Implementación
- [x] Aislar la validación y el mapeo de `Aggregate` en un módulo dedicado.
- [x] Emitir solo SUM/AVG/MEAN de campo numérico simple con clave de grupo tipada y nombres/orden explícitos.
- [x] Mantener lo demás pendiente con motivo y conservar la IR/evidencia.

## Documentación y cierre
- [x] Actualizar el catálogo SAS→DataFlow y OpenSpec con evidencia y límites.
- [x] Ejecutar suite, Ruff y CI integral; registrar Hito 306 y crear commit local.
