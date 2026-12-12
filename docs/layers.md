# The six layers

![The six layers](assets/layers.svg)

Each layer depends on the one below it. A sophisticated orchestration on top of an unversioned repository loses work. A careful loop with vague instructions produces careful work on the wrong thing. Build from the bottom up, and don't start a layer until the one below it is in place.

## 1. Foundation

*Without it nothing holds.*

- **Everything versioned.** Git from the very first line, including the instructions, skills, hooks and evals. They are code.
- **Off-machine backup.** A remote, or a second disk on a schedule. Try a restore once, because a backup that has never been restored is only a guess.
- **Secrets outside the repository.** Use environment variables from a vault or a secrets manager, and never commit them. `.gitignore` covers `.env*`, the guard hook blocks reading them, and gitleaks scans for leaks. The guard hook is a first barrier, not isolation: for real containment add `permissions.deny` rules and OS isolation (a container or devcontainer, a separate user, a worktree per card).
- **Reproducible environment.** Pin language versions, commit the lockfiles, and use a container or a dev environment definition (an example is in `.devcontainer/devcontainer.json`). A fresh clone should build with one documented command.
- **Pinned dependencies,** including CI actions (by full commit SHA) and any agent plugins or MCP servers.

Proof: clone into an empty directory, build, and run the tests.

## 2. Instructions

*The agent's context.*

Instructions come in layers, from the most general to the most specific, and each rule lives in exactly **one** place:

| Level | File | Content |
|---|---|---|
| Global | `~/.claude/CLAUDE.md` | your personal preferences, valid for every project |
| Project | `CLAUDE.md` (root) | what the project is, the commands, the non-negotiables. Under about 60 lines |
| Folder | `<folder>/CLAUDE.md` | conventions and traps specific to that part of the code ([example](../examples/CLAUDE.folder.md)) |
| Role | `.claude/agents/*.md` | what a reviewer or architect does, and its output format |
| Procedure | `.claude/skills/*/SKILL.md` | how to do one recurring thing. Loaded only when relevant |
| Enforcement | `.claude/settings.json`, `.claude/hooks/` | what must never happen, enforced rather than asked for |

Guidelines:

- **Short beats complete.** Every line of `CLAUDE.md` is read on every turn. Move rarely used procedures into skills, which are loaded on demand.
- **Local beats global.** A trap specific to the database layer belongs in that folder's `CLAUDE.md`, not in the root.
- **Enforce what matters.** Anything costly to get wrong goes into a permission, a hook or a script ([method, principle 3](method.md#principle-3-mechanisms-over-sentences)).
- **Keep tools minimal.** Each MCP server or tool you enable adds its descriptions to the context. Enable what the project uses, and nothing more.

## 3. Loop

*The quality of each task.*

The ten steps described in [loop.md](loop.md): specify, plan, red test, code, verify, review, fix, commit, integrate, learn. Each step leaves proof, and the next step starts only when that proof exists.

## 4. Orchestration

*Many agents, no collisions.*

Once a single loop works reliably, several agents can run at the same time. That needs a prioritized queue of cards with dependencies, a lock per card, disjoint file scopes (ideally one git worktree per agent), a STOP file, a preflight, and recovery after a crash. The full design is in [orchestration.md](orchestration.md). Running in parallel without these pieces means agents overwrite each other's work.

## 5. Measurement

*Tells what works.*

A small set of replayable reference tasks (evals) and a handful of metrics: first-pass success, reopen rate, cost per task, and human recovery time. Measurement keeps the method honest. A new rule, prompt or model choice stays only if the numbers don't get worse. See [measuring.md](measuring.md).

## 6. Human

*Decides, approves, owns the irreversible.*

- **Decisions** are recorded with a date and a reason ([decision template](../templates/decision.md), [log](../templates/DECISIONS.md)), so agents don't reopen them.
- **Questions** are batched. Agents collect open questions in the card, and the human answers them in one sitting rather than being interrupted for each one.
- **Phase gates.** The human approves plans for risky cards and merges to `main`.
- **The irreversible stays human:** deploys to production, data deletion, spending money, rewriting shared history, and changing permissions or hooks.
