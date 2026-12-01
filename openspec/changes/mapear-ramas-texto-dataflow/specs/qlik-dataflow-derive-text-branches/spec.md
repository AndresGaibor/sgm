# Qlik DataFlow derive text branches

## ADDED Requirements

### Requirement: Translate safe text literals

The translator SHALL map a standalone non-empty printable ASCII string literal without embedded quotes or macro triggers to a `Calculate fields` string expression. The node MUST remain partial and preserve its source assignment and evidence. Empty, escaped, non-ASCII, or whitespace-padded literals MUST remain pending.

#### Scenario: Plain text assignment

- WHEN a DATA step assigns `'SI'` to a field
- THEN `Calculate fields` emits `'SI'` and preserves the source assignment.

### Requirement: Translate ordered conditional text branches

The translator SHALL map one or two ordered branches whose conditions compare a simple field and signed integer with `=`, `<`, `<=`, `>` or `>=`, or contain at most two equality tests of the same field joined by OR, when every result and the `otherwise` value is a safe text literal. It MUST preserve branch order with nested Qlik `If` and keep the node partial with source assignment and evidence.

#### Scenario: IF or SELECT with simple text branches

- WHEN a DATA step chooses among text literals using one or two simple numeric comparisons
- THEN `Calculate fields` emits nested `If` expressions in SAS order.

#### Scenario: Complex condition stays pending

- WHEN a branch uses AND, mixed fields/operators in OR, or more than two values
- THEN the assignment remains pending.

### Requirement: Preserve SAS text length

All output literals MUST fit the declared SAS String length. Without a declaration, branch results MUST fit the length implied by the first assignment. Otherwise the translator SHALL keep the assignment pending.

#### Scenario: Declared or implied text length is insufficient

- WHEN any result literal is longer than the declared or first-assignment SAS String length
- THEN the assignment remains pending.
