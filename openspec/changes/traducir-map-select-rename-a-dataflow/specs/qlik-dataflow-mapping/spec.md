# Spec Delta

## Purpose

Permite traducir a componentes DataFlow los pasos lineales de selección y renombrado que la IR SAS fusiona dentro de `map`, conservando su secuencia, contexto y trazabilidad.

## ADDED Requirements

### Requirement: Expandir pasos lineales fusionados en componentes DataFlow

El sistema SHALL representar los pasos ordenados de un operador `map` lineal como nodos DataFlow individuales y SHALL conectar las aristas externas del mapa al primer y último nodo resultante.

#### Scenario: DATA step con RENAME y KEEP
- **WHEN** se compila `data work.out; set work.in; rename a=b; keep b; run;`
- **THEN** la salida conserva `Source → Select fields → Select fields → Target`, en el orden `rename` y después `select`, con tres enlaces que conservan los datasets de entrada/salida.

### Requirement: Mapear selección y renombrado conservando incertidumbre

El sistema SHALL mapear pasos `select` y `rename` a candidatos `Select fields`, SHALL conservar sus parámetros y evidencia, y SHALL marcar como pendiente una selección en modo `drop` cuando no pueda demostrar el esquema necesario para enumerar los campos resultantes.

#### Scenario: Selección KEEP con nombres demostrados
- **WHEN** un paso `select` tiene modo `keep` y nombres de campo explícitos
- **THEN** se emite un nodo `Select fields` parcial que conserva esos nombres y explica que la equivalencia de artefacto DataFlow aún no está validada.

#### Scenario: Selección DROP sin esquema de entrada
- **WHEN** un paso `select` tiene modo `drop` y no se conoce el esquema de entrada
- **THEN** se conserva como nodo `Select fields` pendiente con motivo, sin inventar la lista positiva de campos.

#### Scenario: Renombrado de campos
- **WHEN** un paso `rename` contiene pares de campo origen/destino
- **THEN** se emite un nodo `Select fields` parcial que preserva los pares, la evidencia disponible y el orden del mapa.

### Requirement: Conservar pasos no mapeados y mapas ramificados

El sistema SHALL preservar como pendientes los pasos internos sin mapeo implementado y los operadores `map` con ramas, manteniendo parámetros, evidencia y enlaces externos sin asignar procesadores supuestos.

#### Scenario: Paso interno todavía no implementado
- **WHEN** un mapa lineal contiene un paso cuyo tipo aún no se mapea
- **THEN** ese paso aparece como nodo pendiente en su posición original y queda conectado a los pasos anterior y siguiente.

#### Scenario: Mapa con salidas ramificadas
- **WHEN** un operador `map` contiene ramas de salida
- **THEN** se conserva como pendiente sin aplanar las ramas a una cadena lineal, y se mantienen sus aristas originales.

### Requirement: No modificar la IR de origen

El sistema SHALL dejar intactos el grafo IR de entrada, sus operadores, parámetros, evidencia y aristas al producir el grafo DataFlow.

#### Scenario: Mapeo de un grafo compilado
- **WHEN** se traduce un grafo que contiene un `map`
- **THEN** el grafo IR conserva los mismos nodos, parámetros y enlaces que antes de la traducción.
