# Design

## Context

Véase `proposal.md` y `specs/sas-to-qlik-dataflow/spec.md`. El conversor reconoce funciones mediante patrones completos; los dos patrones observados del corpus permanecen pendientes.

## Goals / Non-Goals

**Goals:** agregar únicamente los dos patrones documentados con expresiones completas que serializa `Calculate fields`.

**Non-Goals:** emular otras aridades, transliteración Unicode/SBCS general ni ejecutar la expresión en un tenant.

## Decisions

- Para `INT`, usar `Round` cuando `Fabs(x - Round(x)) <= 1E-12`; fuera de esa tolerancia, usar `Floor` si `x >= 0` y `Ceil` si `x < 0`. Esto conserva la dirección del truncamiento y expresa el fuzz SAS documentado.
- Para `TRANSLATE`, aplicar un `Replace` por carácter desde el último par hacia el primero. Exigir listas ASCII alfabéticas de igual longitud, `from` sin duplicados y conjuntos `to`/`from` disjuntos; así un carácter insertado no se vuelve a traducir en pasos posteriores.
- Rechazar argumentos compuestos o adicionales; no separar argumentos con un parser parcial.
- Mantener nodos parciales por tipos, missing/NULL, precisión numérica, charset SBCS y ejecución de `Calculate fields` no validada.
- No usar `Round` directo para `INT`: cambiaría el resultado de entradas alejadas del entero; no usar `Replace` con listas solapadas porque podría encadenar una sustitución sobre el texto insertado.

## Risks / Trade-offs

- [Riesgo] El comportamiento binario cerca del umbral SAS puede diferir → fórmula explícita, pruebas de frontera local y estado parcial.
- [Riesgo] `TRANSLATE` tiene restricción SAS SBCS y el conector Qlik define su propia codificación → listas solo ASCII y advertencia de charset.

## Migration Plan

Sin migración. Retirar los dos patrones y las pruebas revierte el cambio.

## Open Questions

No hay decisiones pendientes para este subconjunto.

## Ingeniería

- Alternativas consideradas: traducir `INT` solo con `Floor` o `Ceil`, o usar reemplazos encadenados para cualquier lista. Se descartan por cambiar negativos, ignorar fuzz o permitir cascadas.
- Dependencias: ninguna nueva; se reutilizan `If`, `Fabs`, `Round`, `Floor`, `Ceil` y `Replace` permitidos en campos calculados.
- Frontera Talend: no se modifica ni se importa `src/sgm/backend_talend/`.

## Pruebas

- Escribir primero pruebas rojas para la fórmula de `INT`, el subconjunto `TRANSLATE` y sus rechazos.
- Serializar localmente los casos L4 candidatos y verificar sus oráculos, anotando omisiones.
- Ejecutar `uv run ruff check .` y `uv run python tools/ci.py` para corpus, oráculo y regresiones integrales.
