# Tasks

## 1. Pruebas

- [x] 1.1 Añadir y ejecutar en RED casos de `UNION`, `UNION ALL`, orden de ramas y formas con alineación no demostrada.

## 2. Implementación

- [x] 2.1 Preservar en la IR la lista de columnas declarada por rama SQL.
- [x] 2.2 Traducir solo ramas con los mismos nombres simples, únicos y en el mismo orden como `Union` parcial.
- [x] 2.3 Mantener pendientes `SELECT *`, desalineación, `OUTER UNION CORR` y fuentes no SQL.

## 3. Documentación

- [x] 3.1 Actualizar el catálogo SAS→DataFlow y `PROGRESS.md` con fuentes, alcance y límites.

## 4. Cierre

- [x] 4.1 Validar OpenSpec, Ruff y CI integral sobre el árbol final.
- [x] 4.2 Validar el estado y crear commit local `hito 303: traducir UNION a DataFlow`; no hacer push.
