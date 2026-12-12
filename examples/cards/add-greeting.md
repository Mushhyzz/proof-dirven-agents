# EX-001: Add a greeting function

| Field | Value |
|---|---|
| Priority | P1 |
| Depends on | none |
| Status | todo |
| TDD | yes - behavior change |
| Created | 2026-12-01 |

## Why

The app has no way to greet a user by name.

## Scope

```
src/greeting.py
tests/test_greeting.py
```

Coupling beyond these files: none

## Acceptance criteria

- [ ] Given a name, when greet("Ada") is called, then it returns "Hello, Ada!".
- [ ] `scripts/verify.sh` prints `VERIFY: PASS`

## Plan

1. Write a failing test.
2. Make it pass with the smallest change.

## Open questions

- none
