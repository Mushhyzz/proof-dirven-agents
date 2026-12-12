# EX-002: Add a farewell function

| Field | Value |
|---|---|
| Priority | P2 |
| Depends on | none |
| Status | todo |
| TDD | yes - behavior change |
| Created | 2026-12-02 |

## Why

Same need for leaving; disjoint files, so it can run in parallel with EX-001.

## Scope

```
src/farewell.py
tests/test_farewell.py
```

Coupling beyond these files: none

## Acceptance criteria

- [ ] Given a name, when farewell("Ada") is called, then it returns "Goodbye, Ada!".
- [ ] `scripts/verify.sh` prints `VERIFY: PASS`

## Plan

1. Write a failing test.
2. Make it pass with the smallest change.

## Open questions

- none
