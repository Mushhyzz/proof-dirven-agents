# <CARD-ID>: <short imperative title>

| Field | Value |
|---|---|
| Priority | P2 <!-- P0 drop everything · P1 this week · P2 normal · P3 when possible · P4 someday --> |
| Depends on | none <!-- other card ids that must be done first --> |
| Status | todo <!-- todo · reserved · in-progress · review · done · blocked-env · blocked · needs-human --> |
| TDD | yes <!-- yes for any behavior change; no for docs, config, covered refactor --> — reason: <one line> |
| Profiles | none <!-- optional add-ons from profiles/: saas · security · frontend · ai-agents · infrastructure. Comma separated. The core loop always applies. --> |
| Owner | <agent or person> |

## Why

<One or two sentences: the need, who has it, what happens today.>

## Scope

Paths this card may change (copied to `.claude/scope.txt` in the worktree):

```
<src/module/>
<tests/module/>
```

Coupling beyond these files (shared dependency, public API, migration): <none | describe, with compatibility and rollback note>

## Acceptance criteria

Each one checkable by a test or a command.

- [ ] <Given ..., when ..., then ...>
- [ ] <Command `...` outputs / returns ...>

## Plan

1. <step>
2. <step>

Risks: <what could go wrong, what is hard to undo>

## Open questions

- <question for the human, or "none">

## Proof

Filled in during the loop. A card is **done** only with commits, a green
verification on those commits, and a PASS review verdict.

**Red** (step 3), failing on an assertion:
```
$ <test command>
<failing assertion line(s)>
```

**Green** (step 4):
```
$ <test command>
<passing summary>
```

**Verify** (step 5):
```
$ ./scripts/verify.sh
<summary lines, diff --stat, VERIFY: PASS>
```

**Commits**: <sha> <message>, ...

**CI**: <link or summary of the green run for the head SHA>

**Review** (step 6):
```
VERDICT: ...
```

**Failures and causes** (after two failures on one step, write the cause here before restarting fresh):
- <none>
