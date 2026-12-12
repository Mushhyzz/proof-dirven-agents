---
name: verify
description: Run the scripted verification (scope, secrets, types, lint, tests, diff stat) and report its real output. Use before saying a change is ready, before asking for review, and after every fix.
---

# Verify

The script decides whether the change passes; you report what it printed.

## Steps

1. Run `./scripts/verify.sh` (add `--base <ref>` if the card's branch does
   not start from `main`).
2. If it prints `VERIFY: FAIL at <step>`:
   - read the failing step and the output it shows;
   - fix the cause, not the symptom (never weaken a check, skip a test, or
     widen `.claude/scope.txt` to make it pass);
   - run the script again.
3. If the same step fails twice for the same cause, stop. Write the cause in
   one or two sentences in the card and ask for a fresh start.
4. When it prints `VERIFY: PASS`, copy the summary lines and the diff stat
   into the card's Proof section.

## Rules

- Never say "tests pass", "lint is clean" or "ready" without the output that
  shows it, produced after your last change.
- A check that is flaky is a failure until proven otherwise: rerun once, and
  if the result changes, report it as flaky in the card.
- Do not edit `scripts/verify.conf` or `scripts/verify.sh` in a card that is
  not about them.

## Output

```
VERIFY: PASS (or FAIL at <step>)
<summary lines and diff --stat as printed>
```
