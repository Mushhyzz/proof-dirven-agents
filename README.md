# proof-driven-agents

[Français](README.fr.md) · [Method](docs/method.md) · [One-page PDF](docs/method.pdf) · MIT license

A template repository for software projects built with Claude Code, where an agent's work counts only once it has been **proven**. "Done" means a failing test that now passes, command output you can read, and a verdict from a reviewer that never saw the author's reasoning. The method is a ten-step loop and six layers of practice. The environment enforces it with permission rules, a guard hook, verification scripts and templates, so you don't have to rely on the agent following instructions.

![Overview: the ten-step loop, the six layers and the six golden rules](docs/assets/method-overview.png)

> **Use this template.** On GitHub, click **Use this template** → *Create a new repository*. You get a copy of this tree with a fresh history. Then follow [Get started in 10 minutes](#get-started-in-10-minutes).

## Why

Coding agents are fast and fluent, and that fluency is the problem: an agent can report that tests pass when it never ran them, or write a test that passes before the feature exists. It can quietly edit files it was never asked to touch. Asking the agent to be careful doesn't fix this. This template sets up the opposite default. Every step has to leave evidence, a separate agent checks that evidence, and anything dangerous is blocked by a mechanism rather than by a sentence in a prompt.

## The loop

![The ten-step loop](docs/assets/loop.svg)

Each card (one unit of work) goes through ten steps. A step starts only when the previous one has produced its proof.

| # | Step | Proof required before moving on |
|---|------|---------------------------------|
| 1 | **Specify** | Acceptance criteria that a test or a command can check |
| 2 | **Plan** | Steps, files touched and risks, approved by a human or the architect |
| 3 | **Red test** | Test output that fails *on an assertion*, not on an import or config error |
| 4 | **Code** | The smallest change that turns the test green, inside the card's scope |
| 5 | **Verify** | `scripts/verify.sh` prints `VERIFY: PASS` (scope, secrets, types, lint, tests) |
| 6 | **Review** | A fresh-context reviewer's verdict: pass 1 conformance, pass 2 quality |
| 7 | **Fix** | Findings addressed. After two failed attempts, restart in a fresh context with the cause written down |
| 8 | **Commit** | Small commits on one topic. Test and implementation can be separate commits |
| 9 | **Integrate** | The full suite is green on the integration branch before anything reaches `main` |
| 10 | **Learn** | A trap that happened twice becomes a local rule, which is kept only if the evals improve |

Details, failure handling and examples: [docs/loop.md](docs/loop.md).

## The six layers

![The six layers](docs/assets/layers.svg)

Each layer depends on the one below it. If the lower layer is missing, the upper one fails, often without anyone noticing.

1. **Foundation**: everything versioned, an off-machine backup, secrets outside the repository, pinned dependencies, a reproducible environment.
2. **Instructions**: context in layers (global → project → folder → role), a short `CLAUDE.md`, skills loaded on demand, and hooks that enforce what really matters.
3. **Loop**: the ten steps above, run on every card.
4. **Orchestration**: several agents without collisions. A prioritized queue, one lock per card, disjoint scopes, a STOP file, and recovery after a crash.
5. **Measurement**: replayable evals that show whether a change to the method helped.
6. **Human**: decides, approves, and owns the irreversible (deploys, deletions, spending).

More in [docs/layers.md](docs/layers.md).

## Six golden rules

1. **One rule, one place.** Put each instruction at the most local level that works, and keep `CLAUDE.md` short.
2. **Prove with output.** Trust command output, never the agent's own claim that something works.
3. **Test before code.** The test must fail first, and fail because the behavior is missing.
4. **One agent, one scope.** Disjoint files, its own worktree, a reserved card.
5. **Keep what measures better.** A new rule stays only if the evals improve.
6. **The irreversible stays human.** Deploys, deletions, spending and history rewrites need a person.

## Get started in 10 minutes

Prerequisites: `git`, `bash`, `python3` (the guard hook uses it), and Claude Code.

1. **Use this template**, then clone your new repository.
2. **Edit `CLAUDE.md`.** Replace every `<placeholder>` with your project's name, stack and commands. Keep the file under about 60 lines.
3. **Adapt the scripts.** Put your real test command in `scripts/preflight.conf` (`BASE_TEST_CMD`) and your type, lint and test commands in `scripts/verify.conf`.
4. **Run the preflight.**
   ```bash
   ./scripts/preflight.sh      # READY, or BLOCKED with the reason
   bash tests/test_guard.sh    # proves the guard hook blocks what it should
   ```
5. **Write your first card.** Copy `templates/card.md` to a `cards/` folder (or your issue tracker), fill in the acceptance criteria and scope, then ask Claude Code to work it with the `spec`, `red-test` and `verify` skills. Finish with the `reviewer` agent.

To confine an agent to part of the tree, list allowed paths in `.claude/scope.txt` (see [examples/scope.txt](examples/scope.txt)). The guard hook then refuses writes outside it, and `scripts/verify.sh` rejects a diff that strays.

## Adoption path

![Adoption path](docs/assets/adoption.svg)

| When | What | Proof it is in place |
|------|------|----------------------|
| Day 1 | Git from the first line; secrets out of the repo; off-machine backup | `git log` exists; `.gitignore` covers `.env*`; a restore was tried once |
| Day 1 | Pinned environment | Lockfiles committed; a fresh clone builds |
| Day 2 | Instructions: `CLAUDE.md`, permissions, minimal MCP | `CLAUDE.md` under 60 lines; `.claude/settings.json` reviewed |
| Day 2 | Guard hooks | `bash tests/test_guard.sh` green |
| Day 3 | The loop on one real card, reviewed by a fresh agent | A card with red output, `VERIFY: PASS` and a review verdict |
| Week 2 | Parallel work: skills, subagents, worktrees, STOP | Two cards done at the same time without touching the same files |
| Week 2 | Measurement: 5 to 10 evals | A baseline table in `evals/` |

See [docs/adoption.md](docs/adoption.md).

## Repository map

```
.
├── CLAUDE.md                    project instructions (edit the placeholders)
├── .claude/
│   ├── settings.json            permissions allow/deny + guard hook wiring
│   ├── hooks/guard.sh           PreToolUse guard: destructive git, rm, curl|sh, secrets, scope
│   ├── skills/                  spec, red-test, verify, review-two-pass
│   └── agents/                  reviewer (fresh context), architect (cards, decisions)
├── scripts/
│   ├── preflight.sh / .conf     is the environment fit to start a card?
│   └── verify.sh / .conf        scripted proof: scope, secrets, checks, diff stat
├── tests/test_guard.sh          proves the guard hook blocks and allows the right things
├── templates/                   card, decision (ADR), DECISIONS log, eval
├── evals/                       replayable reference tasks (README + example)
├── examples/                    per-folder CLAUDE.md, scope.txt
├── docs/                        method, loop, layers, orchestration, measuring, adoption, FAQ
│   ├── method.pdf               one-page summary
│   └── assets/                  diagrams (Typst sources in assets/src, build.sh)
└── .github/                     CI (no third-party actions), issue templates
```

## FAQ

**Does it cost more tokens?** Per card, yes. The red test, the verification and the separate review all cost something. The bet is that fewer cards get reopened and less human time goes into cleanup. Don't take that on faith: measure it with the evals in [docs/measuring.md](docs/measuring.md), comparing first-pass success, reopen rate and cost per task.

**Which models?** The method doesn't depend on a particular model. A common split is a stronger model to plan and review and a faster one to write code, but check your own split against your evals.

**When should I not use it?** For throwaway prototypes, one-off scripts, or spikes whose only goal is to learn something. There, the proof costs more than the defects it would catch. Keep the Foundation layer anyway.

More in [docs/faq.md](docs/faq.md).

## Roadmap

- **0.1 (this version)**: method, docs, diagrams, guard hook with tests, preflight and verify scripts, skills, agents, templates, CI.
- **Orchestrator (coming soon)**: a script that runs the queue of cards with locks, worktrees, STOP, usage-limit pauses and crash recovery, as designed in [docs/orchestration.md](docs/orchestration.md).
- Later: an eval runner that replays `evals/` and writes the comparison table.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Changes to the method follow the method: a card, proof, and evals for anything that claims an improvement.

## License

[MIT](LICENSE) © proof-driven-agents contributors.
