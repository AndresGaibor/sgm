# Design

## Context

El reconocedor ya admite listas ASCII literales y algunos modificadores aislados de `COMPRESS`. SAS documenta `A` y `L` como clases de letras y limita la función a SBCS; el corpus trae un caso traducible de cada modificador. Qlik `PurgeChar` elimina caracteres de una lista literal sensible a caso.

## Goals / Non-Goals

**Goals:** emitir listas ASCII fijas para las clases `A` y `L` con campo simple y literal vacío.

**Non-Goals:** resolver letras específicas de otras codificaciones/locales, admitir combinaciones, fuentes compuestas o listas explícitas junto a los modificadores, validar missing/NULL o declarar equivalencia total.

## Decisions

- `A` produce la lista ordenada `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`; `L` produce `abcdefghijklmnopqrstuvwxyz`.
- Reutilizar `PurgeChar` preserva el resto del texto y su caso. No aplicar `Upper`/`Lower` al campo, porque alteraría caracteres que SAS conserva.
- La conversión se mantiene parcial por charset y locale desconocidos. Las combinaciones quedan en la ruta pendiente existente.
- Se usa el mapeo en línea que ya existe; un helper o una nueva dependencia no aportan valor para dos listas constantes.

## Risks / Trade-offs

- [SAS puede clasificar letras según la codificación/localización y el dominio puede incluir caracteres no ASCII] → limitar las listas emitidas a ASCII, registrar el estado parcial y no afirmar equivalencia completa.
- [Qlik puede tratar missing/NULL distinto de SAS] → conservar la advertencia existente de missing/NULL y no usar tenant.

## Ingeniería

Alternativa considerada: construir las clases con `Upper`/`Lower` y expresiones dinámicas; se descarta porque transforma el valor de entrada y no conserva los caracteres restantes. No se añade dependencia. La modificación queda en el traductor de expresiones Qlik y sus pruebas; no toca el emisor Talend en `src/sgm/backend_talend/`.

## Pruebas

Las pruebas unitarias cubren las dos expresiones emitidas, estado/evidencia parcial, listas combinadas o no vacías, modificadores compuestos y argumentos complejos. La medición diferencial de corpus debe ganar `l4_108_vec_compress_s_sa` y `l4_110_vec_compress_s_sl` sin regresiones. El cierre corre `uv run python tools/ci.py` para Ruff, suite, cruces, oráculo y tablero.
