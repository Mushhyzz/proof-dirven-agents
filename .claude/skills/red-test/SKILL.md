---
name: red-test
description: Write the failing test first and prove it fails on an assertion, not on an import or configuration error. Use for any card marked TDD yes, before writing production code.
---

# Red test

No production code is written until this skill has produced its proof.

## Steps

1. For each acceptance criterion of the card, write the test that checks it,
   in the project's usual test location and style. Test behavior (inputs and
   outputs), not implementation details.
2. If the code under test does not exist yet, create the minimum needed for
   the test to **run**: an empty function, a stub module, a route returning
   501. No real logic.
3. Run only these tests with the targeted test command from `CLAUDE.md`.
4. Read the failure. It is a valid red only if it comes from an assertion
   about the missing behavior, for example:
   - `AssertionError: expected 400, got 200`
   - `Expected: ["a"]  Received: []`
   It is **not** valid if it is `ModuleNotFoundError`, `ImportError`,
   `SyntaxError`, `Cannot find module`, a fixture or configuration error, or
   a timeout. Fix the setup and run again.
5. If the test passes immediately: either the behavior already exists (tell
   the human, update the card) or the test does not test the requirement
   (rewrite it).
6. Ask yourself: would this test still pass if the implementation returned a
   constant, or skipped the main branch? If yes, strengthen it.
7. Commit the tests on their own when practical: `test: <criterion>`.

## Output (paste into the card's Proof section)

```
RED: <test command>
<the failing assertion line(s), verbatim>
```
