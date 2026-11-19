# Design

## Decisiones

1. La IR SQL conserva `columns_by_branch` para las ramas, con `None` si alguna proyección usa `*`; el orden viene del `SqlTree`.
2. Se emite `Union` únicamente para el `union` SQL sin `op`, sin `outer_union_corr`, con al menos dos entradas y proyecciones explícitas iguales por nombre y orden. Los nombres deben ser identificadores simples y no repetirse dentro de la proyección.
3. `UNION ALL` se representa con `union_all=true`; `UNION` con `union_all=false`. Se conserva `input_order` y `source_params`.
4. El candidato queda parcial por falta de tipos demostrados y validación de la semántica de NULL y duplicados en Qlik. Todo caso que no cumpla las precondiciones permanece `Pending:union`.
5. No se reutilizan mapeos Talend ni se certifica payload `.dfw`.

## Evidencia

- Qlik Cloud Analytics `Union processor`: múltiples entradas, una salida, opción para incluir/excluir duplicados; campos que faltan en una entrada se añaden con valores NULL.
- SAS `SQLPROC`: set operators por posición y tipos correspondientes en p. 129; UNION elimina duplicados en p. 131 y `ALL` los conserva en p. 132.

## Pruebas

- Compilar `UNION` y `UNION ALL` con proyecciones explícitas idénticas y verificar componente, orden y política de duplicados.
- Mantener pendiente nombres/orden diferentes, `SELECT *`, `OUTER UNION CORR` y entradas no SQL.
- Ejecutar prueba dirigida, Ruff, OpenSpec y CI integral.
