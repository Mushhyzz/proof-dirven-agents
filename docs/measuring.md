# Measuring: keep what measures better

Without measurement, a method only grows: every incident adds a rule, and no rule ever leaves. Measurement makes rules earn their place.

## Evals: replayable reference tasks

An **eval** is a real, representative task that you can run again at any time from a fixed starting point. Keep **5 to 10** of them in [`evals/`](../evals/), using [the template](../templates/eval.md):

- **A fixed base:** a commit SHA to start from.
- **The card:** exactly as an agent would receive it.
- **Graders:** checks that decide success, in this order of preference: code (a hidden test or a script), then a rule (grep, a file exists), then a model as judge, then a human. Prefer graders that don't depend on a model.
- **A budget:** a maximum number of turns, time or cost.

Pick evals that cover what the project really does. Include one small bug fix, one feature with tests, one refactor, one task that touches a risky area (migration, public API), and one that **should** be refused or escalated (out of scope, or needing a human decision).

There are two kinds:

- **Capability evals** ask whether the method can do this kind of task at all.
- **Regression evals** are tasks the method used to pass. They must keep passing.

## Metrics

| Metric | Definition | Why it matters |
|---|---|---|
| **First-pass success** | share of evals that pass all graders without human help, on the first run | the main measure of the loop's quality |
| **Reopen rate** | share of cards marked done that are later reopened (failed integration, escaped bug) | shows false "done" |
| **Cost per task** | tokens or money per eval, median and worst case | the price of the proof |
| **Human recovery time** | minutes a person spends fixing or finishing a card | the cost that agents are supposed to remove |

Run each eval more than once when results vary. **Three repeats is a starting threshold, not statistical proof.** A model's output varies from run to run, so three runs can hide a real difference or invent one. The trade-off is plain: more repeats cost more money and wall-clock time, and give a more reliable verdict. Use 3 to screen a change cheaply, 5 to 10 on the evals that decide a keep or reject, and more on critical paths. The comparison table reports the mean and the sample standard deviation of cost and time; when the spread is as large as the difference between A and B, the difference is noise and you need more repeats. Report the variance with the result, not just the mean. `pass@k` (at least one success in *k* runs) measures capability. `pass^k` (all *k* runs succeed) measures reliability, and on critical paths you want reliability.

## The rule for changing the method

> A new rule, prompt change, skill, hook, tool or model choice is **kept only if the evals improve**, or at least don't get worse while something else improves (for example, the same success at lower cost).

`scripts/evals.py` runs the procedure below: `run --label baseline`, then `run --label <change>`, then `compare baseline <change>` (usage and the verdict rule are in [evals/README.md](../evals/README.md)). Each eval file has a small machine-readable `eval` block (base, timeout, repeat, graders as commands) next to the human text. The by-hand method stays valid for graders no script can run.

The procedure:

1. Record a **baseline**: run the evals on the current method and write the table.
2. Make **one** change.
3. Run the evals again under the same conditions.
4. Keep the change if the numbers support it. Otherwise revert it. Record the outcome either way ([decision template](../templates/decision.md)).

The runner's verdict is deliberately simple (keep, reject or inconclusive, with at least 3 runs per side and a 10% noise band on cost and time). It is a screen, not a significance test. Treat "inconclusive" as "run more", not as "keep".

Avoid adopting improvements claimed elsewhere ("30% fewer tokens") without running them through your own evals.

## After release: the feedback loop

Evals are only useful if they track reality. After each release:

- **Every escaped defect becomes an eval** (a bug found after "done", an incident, a recurring error, a UX defect). Reproduce it as a card from the commit before the fix, with a grader that fails on the defect.
- **Every reopened card** gets a one-line cause. When the same cause shows up twice, it becomes a rule (step 10 of the [loop](loop.md#10-learn)), and that rule is tested against the evals like any other.
- **Retire evals** that no longer represent the project, and keep the set small enough to run often.

The eval set grows slowly and on purpose. Each new eval exists because something real went wrong.
