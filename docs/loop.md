# The loop of one task

![The ten-step loop](assets/loop.svg)

A **card** is one unit of work: small enough for one agent session, with a clear scope and checkable acceptance criteria ([template](../templates/card.md)). Each card goes around the loop once. If a step fails, the card goes back to an earlier step, never forward.

General failure rule, applied at every step:

> **Two failures, then a fresh start.** If the same step fails twice, stop patching. Write down the cause in one or two sentences in the card's *Proof* section ("the test fixture assumes UTC", "the scope misses the migration folder"). Then restart the step in a **fresh context** that gets the card and the written cause, not the failed transcript. A long failing conversation tends to drag the agent further into its earlier mistake.

---

## 1. Specify

- **Input:** a need, in a sentence or a ticket.
- **Output:** a filled card. It has a title, priority, dependencies, scope (paths), acceptance criteria and the `TDD: yes/no` decision.
- **Proof required:** every acceptance criterion can be checked by a test or a command. "Works well" doesn't qualify. "`GET /items?limit=0` returns 400" does.
- **Failure handling:** if a criterion can't be made testable, the card isn't ready. Ask the human, or split the card.
- **Tooling:** [`spec` skill](../.claude/skills/spec/SKILL.md), [`architect` agent](../.claude/agents/architect.md).

## 2. Plan

- **Input:** the card.
- **Output:** a short plan covering ordered steps, the files to touch (they must fit the scope), the risks, and what would make the change hard to roll back (migrations, public API, shared dependencies).
- **Proof required:** the plan is approved by a human or by the architect agent. For small cards, the card itself can serve as the plan.
- **Failure handling:** if the plan needs files outside the scope, update the card's scope and dependencies first. Don't widen the scope silently.

## 3. Red test

- **Input:** the acceptance criteria.
- **Output:** one or more tests, committed or staged, and the output of running them.
- **Proof required:** the test fails **on an assertion** about the missing behavior. Paste the failing line into the card.
  - Valid: `AssertionError: expected 400, got 200`, or `expected [] to have length 1`.
  - **Not valid:** `ModuleNotFoundError`, `ImportError`, `SyntaxError`, `Cannot find module`, fixture or configuration errors, timeouts. These show the test can't run. They don't show that the behavior is missing. Fix the test setup (stub the module, create the empty function) until the failure comes from the assertion.
- **Failure handling:** if the test passes immediately, either the behavior already exists (update the card) or the test doesn't test the requirement (rewrite it). Never move on with a test that was never red.
- **Also check:** would the test still pass if the implementation were wrong in an obvious way, for instance returning a constant or skipping a branch? If so, strengthen it. Targeted mutation testing is the systematic version of this question.
- **Skip only when** the card says `TDD: no` (docs, config, pure refactor covered by existing tests). The reviewer checks that the choice was reasonable.
- **Red-test commit policy.** What counts is the **recorded proof**: the card's Proof section holds the command and the failing output (the assertion line) from before the implementation existed. A separate `test: ...` commit that is red is one way to show it, but it is optional. When CI requires **every commit to be green**, land the test and the implementation in one green commit, and keep the RED proof in the card. The reviewer checks the recorded RED output, not the commit order.
- **Tooling:** [`red-test` skill](../.claude/skills/red-test/SKILL.md).

## 4. Code

- **Input:** the red test and the plan.
- **Output:** the smallest change that turns the test green, inside the scope.
- **Proof required:** the same test command, now green, with its output.
- **Failure handling:** if the change needs to touch something outside the scope, stop and go back to step 2. The guard hook refuses writes outside `.claude/scope.txt` anyway.

## 5. Verify

- **Input:** the working tree.
- **Output:** the output of `scripts/verify.sh`.
- **Proof required:** `VERIFY: PASS`. The script checks, in order and stopping at the first failure:
  1. changed files are inside `.claude/scope.txt` (if present);
  2. no secret pattern in added lines;
  3. the checks in `scripts/verify.conf` (types, lint, targeted tests, ...);
  4. a `git diff --stat` for the reviewer.
- **Failure handling:** the script prints the failing step and the last 30 lines of its output. Fix the cause and run it again. Two failures on the same cause means a fresh context, as above.
- **Tooling:** [`verify` skill](../.claude/skills/verify/SKILL.md). The script decides PASS, not the agent.

## 6. Review

- **Input:** the card, the diff (`git diff <base>...HEAD`), and the verification output. **Not** the author's transcript or summary.
- **Output:** a verdict in a fixed format ([reviewer agent](../.claude/agents/reviewer.md)).
- **Proof required:** `VERDICT: PASS`, from two passes:
  - **Pass 1, conformance.** Is each acceptance criterion met and backed by a test? Are all changed files inside the scope? Was the red test genuinely red? Is there anything the card didn't ask for? Part of this is mechanical, and `verify.sh` already does it.
  - **Pass 2, quality.** Correctness, edge cases, error handling, security, readability, tests that test behavior rather than implementation, and the risks of migrations, API contracts and shared dependencies.
- **Failure handling:** `VERDICT: CHANGES` goes to step 7 with numbered findings. `VERDICT: BLOCKED` (the card itself is wrong) goes back to step 1.

## 7. Fix

- **Input:** numbered findings.
- **Output:** a change per finding, or a written reason why a finding is wrong.
- **Proof required:** `VERIFY: PASS` again, and a second review of the changed parts.
- **Failure handling:** after two review rounds that fail on the same finding, restart with a fresh context and the cause in writing. If it still fails, the card goes to the human.

## 8. Commit

- **Input:** a verified, reviewed change.
- **Output:** small commits, each on one topic, with messages that say why ([Conventional Commits](https://www.conventionalcommits.org/) work well: `test:`, `feat:`, `fix:`).
- **Proof required:** SHAs. A card without commits isn't done.
- **Never:** amend or rewrite commits that are already shared, or force-push. The guard hook blocks these anyway.

## 9. Integrate

- **Input:** the card's branch.
- **Output:** the change on the integration branch, then on `main`.
- **Proof required:** the **full** suite is green in CI on the merge result, not only the targeted tests from step 5. Changes to migrations, public APIs or shared dependencies also need explicit compatibility and rollback notes in the card.
- **Failure handling:** a red integration reopens the card. Never leave `main` red, and never "fix forward" without a card.

## 10. Learn

- **Input:** what went wrong during the card, if anything.
- **Output:** at most one new rule, in the most local place that would have prevented the problem (a folder's `CLAUDE.md`, a skill, a check in `verify.conf`, or a hook).
- **Proof required:** the trap happened **at least twice**, and the rule is linked to its cause. When the [evals](measuring.md) are in place, the rule stays only if they don't get worse.
- **Prefer** a check over a sentence: an extra line in `verify.conf` costs no tokens and can't be ignored.
