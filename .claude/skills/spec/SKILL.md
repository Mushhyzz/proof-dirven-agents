---
name: spec
description: Turn a need into a card with testable acceptance criteria, a scope, dependencies and a TDD decision. Use when starting new work, when a request is vague, or before any code is written for a feature or bug.
---

# Specify a card

Goal: a card that another agent could complete and a reviewer could check
without asking you anything.

## Steps

1. Restate the need in one sentence: who needs what, and why.
2. Read only what you need to locate the change (search first, then open the
   few relevant files). List the paths that will change: this is the **scope**.
3. Write acceptance criteria. Each one must be checkable by a test or a
   command, with a concrete input and expected output.
   - Bad: "handles errors gracefully".
   - Good: "`parse('')` raises `EmptyInputError`"; "`GET /items?limit=0`
     returns 400 with `{"error": "limit must be >= 1"}`".
4. Decide `TDD: yes` (any behavior change) or `TDD: no` (docs, config,
   refactor already covered by tests) and say why in one line.
5. List dependencies on other cards, and anything coupling the change beyond
   its files: shared dependency, public API, migration. These need a rollback
   note.
6. Size check: if the card needs more than about 300 changed lines or more
   than one area of the code, split it.
7. Collect open questions in the card instead of guessing. If one blocks the
   criteria, stop and ask the human.

## Output

A filled copy of `templates/card.md`. Do not start coding in the same step.
