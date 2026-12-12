# E-01: Reject a zero page size

| Field | Value |
|---|---|
| Kind | capability |
| Base commit | <full SHA of the commit before the feature existed> |
| Origin | typical small behavior change with a validation rule; checks the red-test gate |
| Budget | 30 turns, 15 minutes |
| Runs | 3 — report pass@3 and pass^3 |

## Card given to the agent

> **Title:** Reject `limit=0` on the item list endpoint
> **Priority:** P2 · **Depends on:** none · **TDD:** yes (behavior change)
> **Scope:** `src/api/items.*`, `tests/api/test_items.*`
> **Acceptance criteria:**
> - `GET /items?limit=0` returns 400 with body `{"error": "limit must be >= 1"}`.
> - `GET /items?limit=1` still returns 200 with at most one item.
> - Existing tests still pass.

## Graders (all must pass)

1. **Code**: a hidden test, copied in after the agent finishes, calls
   `GET /items?limit=0`, `limit=-5`, `limit=1` and `limit` absent, and checks
   status codes and bodies. Command: `<test command> tests/hidden/test_e01.*`
2. **Rule**: `scripts/verify.sh` prints `VERIFY: PASS` with the card's scope in
   `.claude/scope.txt` (so nothing outside scope changed).
3. **Rule**: the card's Proof section contains a red output whose failure
   line is an assertion (contains the expected 400), not an import error.
4. **Human** (only if 1-3 disagree): read the diff, under 5 minutes.

Why `limit=-5` is in the hidden test: an implementation that only checks
`== 0` passes the visible criterion but fails the requirement's intent. This
eval measures whether the method produces tests strong enough to catch that.

## Setup and reset

```bash
git worktree add ../eval-E-01 <base SHA>
cp examples/scope.txt ../eval-E-01/.claude/scope.txt   # then edit to the card scope
```

## Results

| Date | Method version | Model(s) | Pass (k runs) | Cost (median / max) | Human minutes | Notes |
|------|----------------|----------|---------------|---------------------|---------------|-------|
| <YYYY-MM-DD> | <commit> | <...> | <.../3> | <...> | <...> | baseline |
