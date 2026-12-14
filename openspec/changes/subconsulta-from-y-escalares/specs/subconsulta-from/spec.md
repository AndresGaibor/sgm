# Spec Delta

## Purpose
Subconsulta en la cláusula `FROM` de PROC SQL: cómo se calcula en el intérprete del anillo B y cómo se trata en el emisor.

## ADDED Requirements

### Requirement: La subconsulta en FROM se calcula antes que la consulta de fuera
El intérprete SHALL ejecutar la subconsulta de `FROM` como un paso previo y MUST entregar sus filas a la consulta de fuera, sin cambiar sus columnas ni sus valores.

#### Scenario: subconsulta con filtro
- **WHEN** se ejecuta `SELECT s.id FROM (SELECT id, monto FROM WORK.ventas WHERE monto > 15) s`
- **THEN** la salida contiene solo los `id` de las filas con `monto` mayor que 15

#### Scenario: subconsulta correlacionada
- **WHEN** la subconsulta de `FROM` referencia un alias de la consulta de fuera
- **THEN** el paso queda rechazado como no soportado, y no se calcula

### Requirement: El emisor no genera un Job para la subconsulta en FROM sin verificar
El emisor de Talend MUST dejar la subconsulta en `FROM` como pendiente con su motivo mientras no esté verificada en Studio.

#### Scenario: migración con subconsulta en FROM
- **WHEN** se migra un programa con subconsulta en `FROM`
- **THEN** el pendiente correspondiente aparece en `pendientes.md` y el paso no se traduce a un componente
