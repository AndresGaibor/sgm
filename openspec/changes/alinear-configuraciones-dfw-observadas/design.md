# Diseño

`component_for_node` convierte los parámetros lógicos a los nombres, tipos y enums observados: el filtro usa `columnName`/`compareWith`, los cálculos `newColumnName`/`expressionStatement`, los joins camelCase, los campos de sort `fieldPath`/`sortOrder` y el agregado `groupBy` con `fieldPath` y operaciones con `fieldPaths`. `select drop` sin esquema genera `Remove fields` usando los `selectors` observados; queda parcial porque la IR no demuestra que cada campo exista en la fuente.

Los nombres de estados y parámetros se conservan en el grafo IR/lógico; solo cambia su forma de serialización. Los siete procesadores mantienen `$state: CONFIGURED` donde lo muestran las exportaciones. Fuentes y destinos siguen siendo placeholders locales.
