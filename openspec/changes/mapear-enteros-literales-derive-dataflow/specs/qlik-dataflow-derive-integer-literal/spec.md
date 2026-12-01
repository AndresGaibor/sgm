# Qlik DataFlow derive integer literal

## ADDED Requirements

### Requirement: Translate standalone signed integer

The translator SHALL map an assignment whose entire expression is a signed base-10 integer to `Calculate fields`. The node MUST remain partial and preserve its source assignment and evidence. Other literal formats remain pending.

#### Scenario: Positive, zero, or negative integer

- WHEN a DATA step assigns `1`, `0`, or `-4` to a field
- THEN `Calculate fields` emits that integer as the expression
- AND the source assignment and partial status are retained.

### Requirement: Translate conditional integer branches

The translator SHALL map a conditional assignment only when its condition compares a simple field with a signed base-10 integer using `=`, `<`, `<=`, `>` or `>=`, and both branch values are signed base-10 integers. It MUST emit Qlik `If` and keep the node partial with source assignment and evidence.

#### Scenario: Conditional integer assignment

- WHEN a DATA step assigns one integer if a simple field comparison is true and another integer otherwise
- THEN `Calculate fields` emits a Qlik `If` expression
- AND the node remains partial with the source assignment preserved.

#### Scenario: Unsupported condition remains pending

- WHEN the condition is compound or either branch is not an integer
- THEN the assignment remains pending.

#### Scenario: Conditional integer assignment

- WHEN a DATA step assigns one integer if a simple field comparison is true and another integer otherwise
- THEN `Calculate fields` emits a Qlik `If` expression with that comparison and both values
- AND the node remains partial with the source assignment preserved.
