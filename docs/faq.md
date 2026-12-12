# FAQ

### Does this cost more?

Per card, yes. A red test, a scripted verification and a separate review all take tokens and time. The expected return is fewer reopened cards, fewer escaped defects and less human cleanup, but that depends on your project. Measure it: record a baseline with the [evals](measuring.md), then compare first-pass success, reopen rate, cost per task and human recovery time. Two practices keep the cost down:

- the checks run by `scripts/verify.sh` cost no tokens, so prefer a check to a sentence in a prompt;
- a short `CLAUDE.md`, skills loaded on demand and few MCP servers keep the context small on every turn.

### Which models should I use?

Nothing here depends on a particular model. A common split is a stronger model for planning and review and a faster one for writing code. Treat any split as a hypothesis, and keep it only if your evals support it. Keep the reviewer's context fresh, whatever the model.

### When should I not use it?

- Throwaway prototypes and spikes whose only output is learning something.
- One-off scripts you will run once and delete.
- Exploratory data work, where there is no acceptance criterion yet.

Keep the Foundation anyway: version control, no secrets in the repository, and a backup. Bring in the rest when the code starts to matter.

### Do I need TDD for everything?

No. The card's `TDD: yes/no` field records the choice. Use `yes` for any change in behavior. Use `no` for docs, configuration, and refactors already covered by tests. The reviewer checks that the choice was reasonable.

### Why must the red test fail on an assertion?

Because a failure from an import error, a syntax error or a missing fixture only shows the test can't run. It doesn't show that the behavior is missing. Once the import is fixed, such a test can pass without the feature ever being implemented. See [loop.md, step 3](loop.md#3-red-test).

### Why a fresh context for review?

An agent that reviews its own work in the same context shares the reasoning that produced the mistakes. The reviewer gets the card, the diff and the verification output, and nothing else, so it judges the result and not the story. See [the reviewer agent](../.claude/agents/reviewer.md).

### The guard hook blocks something I need. What should I do?

That is the hook doing its job: the action needs a human. Run the command yourself. If it is a recurring false positive, change `guard.sh`, add a test to `tests/test_guard.sh` showing the new behavior, and record the decision. Don't turn the hook off.

### Is the guard hook a security boundary?

No. It is a first barrier, not isolation: a safety net against mistakes, not protection against a determined attacker. A command can be obfuscated in ways that pattern matching won't catch. Real boundaries are the operating system (a container or devcontainer, a separate user, a worktree per card, no production credentials on the machine), `permissions.deny` rules, and the human approving irreversible actions. A minimal [devcontainer example](../.devcontainer/devcontainer.json) is included.

### Does it work with other coding agents?

The method (loop, layers, rules) is tool-agnostic. The `.claude/` folder, the hook format and the skills are specific to Claude Code. `scripts/`, `templates/`, `evals/` and the CI work with any tool.

### Where is the orchestrator?

It is coming soon. [orchestration.md](orchestration.md) describes its design. You can apply the same rules by hand today: worktrees, `scope.txt`, the STOP file, preflight, and the "done" rules.
