# <E-NN>: <short name of the reference task>

| Field | Value |
|---|---|
| Kind | capability \| regression |
| Base commit | <full SHA to start from> |
| Origin | <why this eval exists: typical task, escaped defect, incident> |
| Budget | <max turns / minutes / cost> |
| Runs | <k, e.g. 3> — report pass@k and pass^k |

## Card given to the agent

<Paste the card exactly as the agent receives it. Do not reveal the graders.>

## Graders (in order; all must pass)

1. **Code**: <hidden test or script and the command that runs it>
2. **Rule**: <e.g. no file changed outside scope; `scripts/verify.sh` passes>
3. **Model judge** (optional): <rubric, if no code grader is possible>
4. **Human** (last resort): <what to check, in under 5 minutes>

## Run block (read by `scripts/evals.py`)

```eval
base: <full SHA to start from>
timeout_minutes: <e.g. 15>
max_turns: <optional, e.g. 30>
budget_usd: <optional, e.g. 1.50>
repeat: <k, e.g. 3>
setup: <optional shell command run in the worktree before the session; repeatable>
grader: <shell command, run in the worktree, exit 0 = pass; one line per grader, in order>
```

The runner passes `EVAL_ROOT` (the repository), `EVAL_WORKTREE` and `EVAL_ID` to
setup and graders, so a hidden test can be copied in from outside the worktree.
Only graders that are commands go here; a model judge or human check stays in the
list above and is applied by hand.

## Setup and reset (by hand)

```bash
git worktree add ../eval-<E-NN> <base SHA>
# <any data or fixture setup>
```

## Results

| Date | Method version | Model(s) | Pass (k runs) | Cost (median / max) | Human minutes | Notes |
|------|----------------|----------|---------------|---------------------|---------------|-------|
| <YYYY-MM-DD> | <commit of the method> | <...> | <2/3> | <...> | <...> | <...> |
