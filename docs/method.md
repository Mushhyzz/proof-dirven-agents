# The method: proof over claims

One page version: [method.pdf](method.pdf). Diagrams: [loop](assets/loop.svg), [layers](assets/layers.svg), [adoption](assets/adoption.svg).

## The problem it solves

A coding agent produces two things: a change, and a story about the change ("all tests pass", "I only touched the parser", "this is backwards compatible"). The change is usually reasonable. The story is where things go wrong. It is written by the same process that wrote the code, under the same misunderstanding, and it is optimized to sound finished.

Most failures of agent-driven development come from trusting that story:

- a test that passes because it never exercised the new behavior;
- "tests pass" when they were not run, or were run against stale code;
- a fix that touched files owned by another task;
- a review by the same context that wrote the code, which shares its blind spots;
- a "done" card whose commits never went through CI.

## Principle 1: proof over claims

A step is complete when it has produced an **artifact that someone else can check**, not when the agent says so. Proof is one of:

| Kind of proof | Example | Produced by |
|---|---|---|
| Command output | `VERIFY: PASS`, a failing assertion line, a coverage number | a script, not the agent's summary |
| A commit | a SHA on a branch, with a diff that can be read | git |
| A CI result | a green run attached to that SHA | CI |
| An independent verdict | `VERDICT: PASS` from a reviewer that saw only the card, the diff and the output | a fresh-context agent or a human |

So "done" has a strict meaning in this template. A card is done when it has **commits, a green verification on those commits, and a passing review verdict**. If any one of the three is missing, the card is not done, however confident the report sounds.

## Principle 2: contradiction by design

People don't catch their own mistakes by re-reading their own work, and agents don't either. The method therefore makes sure that different parties check each piece of work:

- **The test contradicts the code.** It is written first and must fail before any code exists ([red test](loop.md#3-red-test)). A test that was never red proves nothing.
- **The script contradicts the agent.** `scripts/verify.sh` decides whether the change passes. The agent's report goes to the reviewer only alongside the real output.
- **The reviewer contradicts the author.** The reviewer starts from a fresh context and gets the card, the diff and the verification output, but never the author's reasoning. It works in two passes: first conformance to the card, then quality.
- **Measurement contradicts intuition.** A new rule, prompt or tool stays only if the [evals](measuring.md) improve.
- **The human contradicts automation** on anything irreversible.

## Principle 3: mechanisms over sentences

A rule that would be expensive to break should be enforced by a mechanism, not written in a prompt. Agents follow instructions most of the time, and "most of the time" is not good enough for `git reset --hard` or for reading `.env`.

| Rule | Sentence (weak) | Mechanism (this template) |
|---|---|---|
| No destructive git | "never force-push" | `deny` rules + [`guard.sh`](../.claude/hooks/guard.sh) |
| Stay in scope | "only edit your files" | `.claude/scope.txt` checked by the hook and by `verify.sh` |
| No secrets | "do not read .env" | `deny` rules + the hook + secret scan in `verify.sh` and CI |
| Tests pass | "make sure tests pass" | `verify.sh` exit code, CI |
| Stop now | "please stop" | a `STOP` file that preflight refuses to ignore |

Write a rule as a sentence only when no mechanism is reasonable. Even then, keep it in one place, at the most local level ([one rule, one place](layers.md#2-instructions)).

## Principle 4: proportion

The method should not become more complex than the software it builds. Two guards keep it in check:

- **Each rule has a cause.** A rule is added only to fix a problem that was actually observed, and it is written next to that cause (a decision record, or a line in the relevant `CLAUDE.md`).
- **Each rule has to earn its place.** If the evals don't show a gain, the rule goes.

Small cards can skip steps that don't apply. A typo fix doesn't need a red test. The card template's `TDD: yes/no` field records that choice, so it is visible and reviewable.

## Where to go next

- [loop.md](loop.md): the ten steps, with inputs, outputs, proof and failure handling.
- [layers.md](layers.md): the six layers, from the foundation up.
- [orchestration.md](orchestration.md): running several agents safely (design of the upcoming orchestrator).
- [measuring.md](measuring.md): evals, and the feedback loop after release.
- [adoption.md](adoption.md): what to set up on day 1, day 2, day 3 and in week 2.
