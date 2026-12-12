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

## Running them

`scripts/evals.py` replays the evals. Each eval file carries a fenced `eval`
block (base commit, timeout, repeat, graders as shell commands; see
`templates/eval.md`). Settings are in `evals.conf` at the root.

```bash
scripts/evals.py run --label baseline --dry-run     # print the plan, write nothing
scripts/evals.py run --label baseline --repeat 3    # all evals, 3 runs each
scripts/evals.py run --label new-rule --only E-01,E-02
scripts/evals.py compare baseline new-rule --out evals/results/compare-baseline-vs-new-rule.md
```

For every run it creates a temporary detached worktree at the base commit, runs
a fresh writer session with the card text, runs the graders in the worktree
(all must exit 0), appends one JSON line (pass, reason, cost, duration, grader
exit codes) to `evals/results/<label>.jsonl`, and removes the worktree. Your
working tree and branches are never touched, and nothing is pushed. A run over
the timeout or over `budget_usd` fails. An eval whose base or graders are still
placeholders is skipped (an error when named with `--only`). On a usage limit
the run stops and records nothing for that run.

Result files are small and meant to be committed, so a decision record can
point at them.

`compare A B` prints a table per eval and overall: success rate, mean cost and
duration (each with its sample standard deviation, `±`), deltas, and a verdict.

| Verdict | When |
|---|---|
| **keep** | success does not drop and at least one metric improves (success up, or mean cost or time down by more than 10%) |
| **reject** | success drops, or cost or time gets worse by more than 10% with no gain |
| **inconclusive** | fewer than 3 runs on either side, or nothing moves beyond the 10% noise band |

The verdict is a screen, not a proof. **Three repeats is a starting threshold,
not statistical proof.** More repeats cost more money and time but give a
steadier verdict: use 3 to screen, 5 to 10 for the evals that decide, and
report the standard deviation with the result. If the spread is as large as
the delta, run more repeats. Read the per-eval rows before you decide, and
write the outcome as a decision record.

### By hand (fallback)

When the runner does not fit (a grader that needs a human, an environment it
cannot reproduce):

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
- `results/<label>.jsonl`: runner output, one line per run (created by `scripts/evals.py`).
