## ADDED Requirements

### Requirement: Suite incremental
`tools/pruebas_incrementales.py` SHALL correr solo los módulos de prueba cuya clave (archivo, imports transitivos, datos citados) cambió.

#### Scenario: Sin cambios
- **WHEN** nada cambió desde el último verde
- **THEN** no se corre ningún módulo y el código de salida es 0

#### Scenario: Entrada cambiada
- **WHEN** cambia el archivo de un módulo, un módulo que importa o un dato que cita
- **THEN** ese módulo se vuelve a correr

### Requirement: Rojo no se cachea
Un módulo con fallos o error de colección MUST NOT quedar en la caché.

#### Scenario: Módulo rojo
- **WHEN** un módulo falla
- **THEN** su entrada no está en la caché y se selecciona de nuevo

### Requirement: Suite completa periódica
La herramienta SHALL correr la suite completa si no hay caché, cambió la sal, o la última completa tiene más de 24 h.

#### Scenario: Vigencia vencida
- **WHEN** la última completa tiene 25 h
- **THEN** el modo es completa

### Requirement: Caché de medir_real
`tools/medir_real.py` SHALL reutilizar la medida de un proyecto si el código de su destino no cambió.

#### Scenario: Segunda corrida
- **WHEN** se repite la medición sin cambios
- **THEN** no se recalcula ningún proyecto

### Requirement: Compilaciones reutilizadas
Las pruebas SHALL reutilizar la compilación de `client_large.sas` mientras no cambien `src/`, `rules/`, `schemas/`, `env/` y `decisiones/`.

#### Scenario: Segunda llamada
- **WHEN** se pide el mismo resultado con las mismas entradas
- **THEN** no se vuelve a calcular
