# EX-003: Expose both functions in a CLI

| Field | Value |
|---|---|
| Priority | P2 |
| Depends on | EX-001, EX-002 |
| Status | todo |
| TDD | yes - behavior change |
| Created | 2026-12-03 |

## Why

Users want to call both from the command line.

## Scope

```
src/cli.py
tests/test_cli.py
```

Coupling beyond these files: none

## Acceptance criteria

- [ ] Command `python src/cli.py hello Ada` prints "Hello, Ada!".
- [ ] `scripts/verify.sh` prints `VERIFY: PASS`

## Plan

1. Write a failing test.
2. Make it pass with the smallest change.

## Open questions

- none
