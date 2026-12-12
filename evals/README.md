# Evals

Replayable reference tasks that tell whether a change to the method (a rule,
a prompt, a skill, a hook, a model choice) helps or hurts. The rationale and
metrics are in [docs/measuring.md](../docs/measuring.md).

## Rules

- Keep **5 to 10** evals. Each starts from a fixed commit and has graders
  that decide success without asking the agent.
- Cover the project's real work: a bug fix, a feature with tests, a refactor,
  a risky change (migration, public API), and one task that **should** be
  refused or escalated.
- Every escaped defect (found after "done", in production, or by a user)
  becomes a new eval, reproduced from the commit before the fix.
- Retire evals that no longer represent the project.

## Running them (by hand, until the eval runner exists)

1. For each eval, create a worktree at its base commit.
2. Give the agent the card, exactly as written, in a fresh session.
3. Stop at the budget. Run the graders. Record the row in the eval's
   Results table: pass or fail, cost, human minutes.
4. Repeat k times when results vary.

## Comparing

Record a baseline before changing anything. Change **one** thing, rerun
under the same conditions, and keep the change only if first-pass success,
reopen rate, cost per task or human recovery time improve without the others
getting worse. Write the outcome as a decision record.

## Files

- `E-01-example.md`: a complete example to copy (template: `templates/eval.md`).
