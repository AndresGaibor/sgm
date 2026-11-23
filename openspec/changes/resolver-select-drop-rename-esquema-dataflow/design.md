# Diseño

El adaptador consume nombres de `Operator.schema` del predecesor inmediato. En `map.steps`, propaga solo las transformaciones de columnas conocidas: `rename`, `select keep` y `select drop`. Si el esquema no está disponible o un paso puede cambiarlo sin una regla demostrada, las operaciones dependientes quedan pendientes.

Para `rename`, genera una selección explícita de todos los campos del esquema; asigna `output` solo a las columnas renombradas. Se validan origen existente, nombres simples, unicidad y colisiones. Para `drop`, calcula los campos restantes en el orden de entrada y los emite como `keep`, porque `field-selector` requiere campos positivos explícitos.

Los nodos siguen parciales: el esquema resuelve la pérdida de columnas, pero no prueba la equivalencia del procesador en Qlik. No se cambia parser, IR compartida, tenant ni API.
