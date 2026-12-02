# Spec Delta

## Purpose

Define cómo el traductor resuelve referencias simples cualificadas de `PROC SQL` cuando una única entrada demuestra el dataset referenciado, sin inferir alias ni esquemas no disponibles.

## ADDED Requirements

### Requirement: Mapear referencias cualificadas de una proyección SQL

El traductor SHALL mapear referencias simples `dataset.campo` de una proyección `PROC SQL` a `Select fields` solo cuando exista una única entrada `read` cuyo nombre final de dataset coincida con el calificador, ignorando mayúsculas/minúsculas.

#### Scenario: Calificador coincide con la entrada única
- **WHEN** una proyección SQL usa campos simples cualificados por el nombre del dataset de su única entrada `read`, con nombres origen y destino únicos
- **THEN** el traductor emite `Select fields` en el orden declarado, elimina el calificador de cada campo de origen y conserva los alias como pares origen-salida

#### Scenario: Calificador sin correspondencia demostrada
- **WHEN** el calificador no coincide con el nombre final del dataset de la entrada, hay varias entradas o algún campo no es un identificador simple
- **THEN** el traductor mantiene el mapeo pendiente existente y no emite `Select fields` por esta regla

#### Scenario: Campo y configuración Qlik sin validar
- **WHEN** la referencia cualificada se mapea usando solo la identidad del dataset demostrada por la IR
- **THEN** el nodo conserva estado parcial y una nota que informa que el esquema real y la configuración en Qlik no fueron comprobados
