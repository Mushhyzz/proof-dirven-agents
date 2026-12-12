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

## Setup and reset

```bash
git worktree add ../eval-<E-NN> <base SHA>
# <any data or fixture setup>
```

## Results

| Date | Method version | Model(s) | Pass (k runs) | Cost (median / max) | Human minutes | Notes |
|------|----------------|----------|---------------|---------------------|---------------|-------|
| <YYYY-MM-DD> | <commit of the method> | <...> | <2/3> | <...> | <...> | <...> |
