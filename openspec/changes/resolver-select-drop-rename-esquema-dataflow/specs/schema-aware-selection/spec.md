# Selección y renombrado con esquema

## ADDED Requirements

### Requirement: Resolver DROP usando el esquema completo de entrada
The translator MUST convertir `select drop` en una lista explícita de campos conservados solo cuando el esquema inmediato sea completo, válido y no ambiguo.

#### Scenario: Descartar una columna conocida
- **GIVEN** una operación DROP y un esquema de entrada completo
- **WHEN** el traductor mapea el operador
- **THEN** emite `Select fields` con todos los campos no descartados en el orden del esquema
- **AND** el nodo conserva estado parcial hasta validación semántica de Qlik

### Requirement: Preservar columnas no renombradas
The translator MUST incluir todos los campos del esquema en la configuración de `Select fields` al traducir RENAME.

#### Scenario: Renombrar una columna en una tabla
- **GIVEN** un esquema con el campo a renombrar y otras columnas
- **WHEN** el traductor convierte RENAME
- **THEN** la salida renombra el campo declarado y conserva los demás
- **AND** un origen ausente, nombre ambiguo o destino duplicado queda pendiente

### Requirement: Propagar solo esquemas demostrables
The translator MUST propagar el conjunto de columnas por pasos lineales cuyo efecto esté representado explícitamente.

#### Scenario: Renombrar y luego descartar
- **GIVEN** pasos lineales RENAME y DROP con esquema de entrada
- **WHEN** se traduce el `map`
- **THEN** DROP se resuelve usando los nombres posteriores al renombrado
- **AND** una falta de esquema o una transformación desconocida impide inferir columnas posteriores
