# Spec Delta

## Purpose

Permite traducir expresiones SAS sencillas a expresiones de campos calculados Qlik DataFlow con límites explícitos para las equivalencias incompletas.

## ADDED Requirements

### Requirement: Traducir IFN e IFC con argumentos simples
El traductor SHALL emitir una expresión de `Calculate fields` para `IFN` e `IFC` cuando la condición y todas las ramas sean identificadores simples, y SHALL marcarla parcial mientras tipos y missing/NULL no estén validados en el conector real.

#### Scenario: Tres argumentos
- **WHEN** una asignación usa `IFN` o `IFC` con condición, rama verdadera y rama falsa simples
- **THEN** la expresión Qlik devuelve la rama verdadera para condición no missing y distinta de cero, y la falsa para cero o missing SAS

#### Scenario: Cuatro argumentos
- **WHEN** una asignación usa `IFN` o `IFC` con una cuarta rama simple para missing
- **THEN** la expresión Qlik devuelve esa rama si la condición es missing y conserva la selección true/false en otro caso

#### Scenario: Argumentos no simples
- **WHEN** alguna condición o rama contiene una expresión compuesta, literal o llamada anidada
- **THEN** el traductor conserva la asignación como `Pending:derive`

#### Scenario: Validación incompleta
- **WHEN** una expresión simple se traduce sin validar tipos y representación missing/NULL del origen en Qlik real
- **THEN** el nodo `Calculate fields` mantiene estado parcial e informa estos límites
