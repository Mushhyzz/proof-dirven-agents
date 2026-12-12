<p align="center">
  <img src="docs/assets/banner.svg" alt="proof-driven-agents" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-14b8a6?labelColor=0f172a&style=flat-square" alt="license: MIT"> <img src="https://img.shields.io/badge/Claude_Code-ready-7c3aed?labelColor=0f172a&style=flat-square" alt="Claude Code ready"> <img src="https://img.shields.io/badge/method-proof--driven-2563eb?labelColor=0f172a&style=flat-square" alt="method: proof-driven"> <img src="https://img.shields.io/badge/PRs-welcome-ec4899?labelColor=0f172a&style=flat-square" alt="PRs welcome"> <img src="https://img.shields.io/badge/template-use_this_template-f59e0b?labelColor=0f172a&style=flat-square" alt="template">
</p>

<p align="center">
  <a href="#why">Why</a> · <a href="#loop">Loop</a> · <a href="#layers">Layers</a> · <a href="#rules">Rules</a> · <a href="#start">Get started</a> · <a href="#adoption">Adoption</a> · <a href="#profiles">Profiles</a> · <a href="#map">Map</a> · <a href="#faq">FAQ</a> · <a href="#roadmap">Roadmap</a>
</p>

<p align="center">
  <a href="README.fr.md">Français</a> · <a href="docs/method.md">Method</a> · <a href="docs/method.pdf">One-page PDF</a> · <a href="LICENSE">MIT license</a>
</p>

A template repository for software projects built with Claude Code, where an agent's work counts only once it has been **proven**. "Done" means a failing test that now passes, command output you can read, and a verdict from a reviewer that never saw the author's reasoning. The method is a ten-step loop and six layers of practice. The environment enforces it with permission rules, a guard hook, verification scripts and templates, so you don't have to rely on the agent following instructions.

> *An agent does not earn trust by being fast or convincing. It earns it because its work can be verified.*

![Overview: the ten-step loop, the six layers and the six golden rules](docs/assets/method-overview.png)

> [!TIP]
> **Use this template.** On GitHub, click **Use this template** → *Create a new repository*. You get a copy of this tree with a fresh history. Then follow [Get started in 10 minutes](#start).

## <a id="why"></a><img src="docs/assets/icons/section-why.svg" width="22" height="22" align="top" alt=""> Why

Coding agents are fast and fluent, and that fluency is the problem: an agent can report that tests pass when it never ran them, or write a test that passes before the feature exists. It can quietly edit files it was never asked to touch. Asking the agent to be careful doesn't fix this. This template sets up the opposite default. Every step has to leave evidence, a separate agent checks that evidence, and anything dangerous is blocked by a mechanism rather than by a sentence in a prompt.

## <a id="loop"></a><img src="docs/assets/icons/section-loop.svg" width="22" height="22" align="top" alt=""> The loop

![The ten-step loop](docs/assets/loop.svg)

Each card (one unit of work) goes through ten steps. A step starts only when the previous one has produced its proof.

| | # | Step | Proof required before moving on |
|:-:|:-:|------|---------------------------------|
| <img src="docs/assets/icons/step-01-specify.svg" width="20" height="20" align="top" alt=""> | 1 | **Specify** | Acceptance criteria that a test or a command can check |
| <img src="docs/assets/icons/step-02-plan.svg" width="20" height="20" align="top" alt=""> | 2 | **Plan** | Steps, files touched and risks, approved by a human or the architect |
| <img src="docs/assets/icons/step-03-red-test.svg" width="20" height="20" align="top" alt=""> | 3 | **Red test** | Test output that fails *on an assertion*, not on an import or config error |
| <img src="docs/assets/icons/step-04-code.svg" width="20" height="20" align="top" alt=""> | 4 | **Code** | The smallest change that turns the test green, inside the card's scope |
| <img src="docs/assets/icons/step-05-verify.svg" width="20" height="20" align="top" alt=""> | 5 | **Verify** | `scripts/verify.sh` prints `VERIFY: PASS` (scope, secrets, types, lint, tests) |
| <img src="docs/assets/icons/step-06-review.svg" width="20" height="20" align="top" alt=""> | 6 | **Review** | A fresh-context reviewer's verdict: pass 1 conformance, pass 2 quality |
| <img src="docs/assets/icons/step-07-fix.svg" width="20" height="20" align="top" alt=""> | 7 | **Fix** | Findings addressed. After two failed attempts, restart in a fresh context with the cause written down |
| <img src="docs/assets/icons/step-08-commit.svg" width="20" height="20" align="top" alt=""> | 8 | **Commit** | Small commits on one topic. Test and implementation can be separate commits |
| <img src="docs/assets/icons/step-09-integrate.svg" width="20" height="20" align="top" alt=""> | 9 | **Integrate** | The full suite is green on the integration branch before anything reaches `main` |
| <img src="docs/assets/icons/step-10-learn.svg" width="20" height="20" align="top" alt=""> | 10 | **Learn** | A trap that happened twice becomes a local rule, which is kept only if the evals improve |

Details, failure handling and examples: [docs/loop.md](docs/loop.md).

## <a id="layers"></a><img src="docs/assets/icons/section-layers.svg" width="22" height="22" align="top" alt=""> The six layers

![The six layers](docs/assets/layers.svg)

> [!IMPORTANT]
> Each layer depends on the one below it. If the lower layer is missing, the upper one fails, often without anyone noticing.

<table>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-1-foundation.svg" width="26" height="26" align="top" alt=""></td><td><b>1. Foundation</b></td><td>everything versioned, an off-machine backup, secrets outside the repository, pinned dependencies, a reproducible environment.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-2-instructions.svg" width="26" height="26" align="top" alt=""></td><td><b>2. Instructions</b></td><td>context in layers (global → project → folder → role), a short <code>CLAUDE.md</code>, skills loaded on demand, and hooks that enforce what really matters.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-3-loop.svg" width="26" height="26" align="top" alt=""></td><td><b>3. Loop</b></td><td>the ten steps above, run on every card.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-4-orchestration.svg" width="26" height="26" align="top" alt=""></td><td><b>4. Orchestration</b></td><td>several agents without collisions. A prioritized queue, one lock per card, disjoint scopes, a STOP file, and recovery after a crash.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-5-measurement.svg" width="26" height="26" align="top" alt=""></td><td><b>5. Measurement</b></td><td>replayable evals that show whether a change to the method helped.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-6-human.svg" width="26" height="26" align="top" alt=""></td><td><b>6. Human</b></td><td>decides, approves, and owns the irreversible (deploys, deletions, spending).</td></tr>
</table>

More in [docs/layers.md](docs/layers.md).

## <a id="rules"></a><img src="docs/assets/icons/section-rules.svg" width="22" height="22" align="top" alt=""> Six golden rules

<table>
<tr><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-1-one-place.svg" width="36" height="36" align="top" alt=""><br><b>One rule, one place</b><br>Put each instruction at the most local level that works, and keep <code>CLAUDE.md</code> short.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-2-prove-output.svg" width="36" height="36" align="top" alt=""><br><b>Prove with output</b><br>Trust command output, never the agent's own claim that something works.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-3-test-first.svg" width="36" height="36" align="top" alt=""><br><b>Test before code</b><br>The test must fail first, and fail because the behavior is missing.</td></tr>
<tr><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-4-one-scope.svg" width="36" height="36" align="top" alt=""><br><b>One agent, one scope</b><br>Disjoint files, its own worktree, a reserved card.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-5-keep-measured.svg" width="36" height="36" align="top" alt=""><br><b>Keep what measures better</b><br>A new rule stays only if the evals improve.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-6-human-irreversible.svg" width="36" height="36" align="top" alt=""><br><b>The irreversible stays human</b><br>Deploys, deletions, spending and history rewrites need a person.</td></tr>
</table>

## <a id="start"></a><img src="docs/assets/icons/section-start.svg" width="22" height="22" align="top" alt=""> Get started in 10 minutes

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

> [!NOTE]
> To confine an agent to part of the tree, list allowed paths in `.claude/scope.txt` (see [examples/scope.txt](examples/scope.txt)). The guard hook then refuses writes outside it, and `scripts/verify.sh` rejects a diff that strays.

> [!WARNING]
> The guard hook is a **first barrier, not a sandbox**. Add `permissions.deny` rules and real isolation: a container or devcontainer (example in [.devcontainer/devcontainer.json](.devcontainer/devcontainer.json)), a separate user, a worktree per card. See [SECURITY.md](SECURITY.md).

## <a id="adoption"></a><img src="docs/assets/icons/section-adoption.svg" width="22" height="22" align="top" alt=""> Adoption path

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

## <a id="profiles"></a><img src="docs/assets/icons/section-profiles.svg" width="22" height="22" align="top" alt=""> Profiles

The core (loop and layers) stays stable and mandatory. Instead of adding layers, **optional profiles** add extra requirements to the cards that need them. A card opts in with a `Profiles:` field; `scripts/verify.sh` then runs the profile's extra checks (`[profile]` lines in `scripts/verify.conf`).

| Profile | Extra requirements |
|---|---|
| [saas](profiles/saas.md) | API contracts, reversible migrations, authorization tests, timeouts, retries and idempotency |
| [security](profiles/security.md) | threat model per feature, chosen OWASP ASVS level, SBOM, secret scanning, pinned dependencies |
| [frontend](profiles/frontend.md) | design system tokens and components, responsive breakpoints, visual regression, WCAG accessibility, UX review |
| [ai-agents](profiles/ai-agents.md) | evals, traces, cost per task, output quality graders, prompt and version tracking |
| [infrastructure](profiles/infrastructure.md) | reproducible IaC, tested rollback, logs, metrics and alerts, a backup restore drill |

Do not impose every control on every small task: a profile applies to the cards that touch what it protects. See [profiles/README.md](profiles/README.md).

## <a id="map"></a><img src="docs/assets/icons/section-map.svg" width="22" height="22" align="top" alt=""> Repository map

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
│   ├── verify.sh / .conf        scripted proof: scope, secrets, checks, diff stat
│   ├── orchestrate.py           card queue runner (+ orchestrate.conf at the root)
│   └── evals.py                 eval runner and comparison table (+ evals.conf at the root)
├── tests/                       test_guard.sh (guard hook), test_orchestrate.py, test_evals.py, test_verify.py
├── profiles/                    optional add-ons per card: saas, security, frontend, ai-agents, infrastructure
├── .devcontainer/               minimal container example (isolation, not the guard hook)
├── templates/                   card, decision (ADR), DECISIONS log, eval
├── evals/                       replayable reference tasks (README + example; results/ from the runner)
├── examples/                    per-folder CLAUDE.md, scope.txt, example cards
├── docs/                        method, loop, layers, orchestration, measuring, adoption, FAQ
│   ├── method.pdf               one-page summary
│   └── assets/                  diagrams (Typst sources in assets/src, build.sh)
└── .github/                     CI (no third-party actions), issue templates
```

## <a id="faq"></a><img src="docs/assets/icons/section-faq.svg" width="22" height="22" align="top" alt=""> FAQ

<details>
<summary><b>Does it cost more tokens?</b></summary>

Per card, yes. The red test, the verification and the separate review all cost something. The bet is that fewer cards get reopened and less human time goes into cleanup. Don't take that on faith: measure it with the evals in [docs/measuring.md](docs/measuring.md), comparing first-pass success, reopen rate and cost per task.

</details>

<details>
<summary><b>Which models?</b></summary>

The method doesn't depend on a particular model. A common split is a stronger model to plan and review and a faster one to write code, but check your own split against your evals.

</details>

<details>
<summary><b>When should I not use it?</b></summary>

For throwaway prototypes, one-off scripts, or spikes whose only goal is to learn something. There, the proof costs more than the defects it would catch. Keep the Foundation layer anyway.

</details>

More in [docs/faq.md](docs/faq.md).

## <a id="roadmap"></a><img src="docs/assets/icons/section-roadmap.svg" width="22" height="22" align="top" alt=""> Roadmap

- **0.1**: method, docs, diagrams, guard hook with tests, preflight and verify scripts, skills, agents, templates, CI.
- **0.2**: the orchestrator, `scripts/orchestrate.py`, which runs the queue of cards with locks, worktrees, STOP, usage-limit pauses, crash recovery and a proof gate, as described in [docs/orchestration.md](docs/orchestration.md).
- **0.3**: the eval runner, `scripts/evals.py`, which replays `evals/` in temporary worktrees, runs the graders `k` times and writes the comparison table with a keep, reject or inconclusive verdict, as described in [docs/measuring.md](docs/measuring.md).
- **0.4 (this version)**: profiles (`profiles/`) and hardening: STOP checked between stages, heartbeat locks, full crash recovery (untracked files too), the guard hook documented as a first barrier rather than a sandbox, and standard deviation in the eval comparison.

## <a id="contributing"></a><img src="docs/assets/icons/section-security.svg" width="22" height="22" align="top" alt=""> Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Changes to the method follow the method: a card, proof, and evals for anything that claims an improvement.

## <a id="license"></a><img src="docs/assets/icons/section-license.svg" width="22" height="22" align="top" alt=""> License

[MIT](LICENSE) © proof-driven-agents contributors.
