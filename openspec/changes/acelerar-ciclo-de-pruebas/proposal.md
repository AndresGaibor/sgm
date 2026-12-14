## Why

El cierre de un hito corre la suite completa (234 s) aunque cambie una línea; 79 de 175 suites fueron repeticiones sobre el mismo commit. Los agentes pierden horas esperando.

## What Changes

- `tools/pruebas_incrementales.py` corre solo los módulos de prueba cuyas entradas cambiaron (grafo estático de imports y datos citados).
- `tools/ci.py` la usa; la suite completa sin caché se fuerza cada 24 h o si cambia la sal.
- Se elimina `tools/ciclo_rapido.py`; el tablero pasa a ser opcional.
- `tools/medir_real.py` reutiliza medidas; las pruebas reutilizan compilaciones pesadas.
- `AGENTS.md` dice qué no ejecutar.

## Capabilities

### New Capabilities
- `ciclo-de-pruebas`: selección incremental, cachés de desarrollo.

### Modified Capabilities

## Impact

Solo `tools/`, `tests/`, `docs/` y `AGENTS.md`. No toca `src/` ni `src/sgm/backend_talend/`.

## Historias de usuario

1. Como agente que cierra un hito, quiero que `tools/ci.py` solo vuelva a correr los módulos cuyas entradas cambiaron, para que el cierre tarde segundos. Criterios: sin cambios no corre ningún módulo; un módulo cuyo archivo, imports transitivos o datos citados cambian se vuelve a correr.
2. Como agente que arregla una prueba roja, quiero que el siguiente cierre corra lo que falló y lo que el arreglo toca. Criterio: un módulo rojo nunca queda en caché.
3. Como responsable del repo, quiero la suite completa sin caché cada 24 h y cuando cambie la sal.
4. Como agente que mide el corpus real, quiero que `medir_real.py` reutilice la medida si el código del destino no cambió.
5. Como agente que itera sobre pruebas del programa grande, quiero reutilizar su compilación mientras código y reglas no cambien.
