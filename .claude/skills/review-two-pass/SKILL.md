---
name: review-two-pass
description: Review a change in two passes, conformance to the card then quality, using only the card, the diff and the verification output. Use when asked to review a branch or a card, ideally through the reviewer agent in a fresh context.
---

# Two-pass review

Inputs: the card, `git diff <base>...HEAD`, and the output of
`scripts/verify.sh`. Do not use the author's summary or transcript; if you
were the author, stop and ask for the `reviewer` agent instead.

## Pass 1: conformance (does it do what the card says, and only that?)

- [ ] Each acceptance criterion is implemented **and** covered by a test.
- [ ] For `TDD: yes`, the card shows a red output that fails on an assertion;
      `git log` shows the test was not written after the code that makes it pass.
- [ ] Every changed file is inside the card's scope.
- [ ] Nothing was changed that the card did not ask for (drive-by refactors,
      formatting of unrelated files, new dependencies).
- [ ] `VERIFY: PASS` is present and was produced on the reviewed commit.

Any failure here is a finding; do not start pass 2 until pass 1 is clean or
its findings are written.

## Pass 2: quality (is it correct, safe and maintainable?)

- [ ] Correctness: edge cases (empty, null, limits, unicode, time zones),
      error paths, concurrency.
- [ ] Tests check behavior, would fail if the logic were wrong, and do not
      depend on order, time or network.
- [ ] Security: input validation, injection, secrets, permissions, logging of
      sensitive data.
- [ ] Coupling: public API, shared dependencies, migrations — is there a
      compatibility and rollback note?
- [ ] Readability: names, size of functions, comments that explain why.

## Verdict format

```
VERDICT: PASS | CHANGES | BLOCKED
Pass 1 (conformance): OK | n finding(s)
Pass 2 (quality): OK | n finding(s)
Findings:
1. [blocking|minor] <file>:<line> - <problem> - <expected change>
Evidence checked: <commands run or outputs read>
```

`PASS` only with zero blocking findings. `BLOCKED` means the card itself is
wrong or unclear and must go back to Specify.
