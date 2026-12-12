# Security policy

## Scope

This repository is a template: documentation, shell scripts, a Claude Code
hook and configuration. The parts with security relevance are:

- `.claude/hooks/guard.sh`: a safety net that refuses some dangerous actions;
- `.claude/settings.json`: permission rules;
- `scripts/verify.sh` and `.gitleaks.toml`: secret detection.

## What the guard hook is and is not

`.claude/hooks/guard.sh` is a **first barrier, not isolation**. It and the
permission rules reduce the impact of **mistakes** by an agent (a destructive
git command, reading a `.env` file, writing outside the card's scope). They do
not contain a process and do not stop a determined attacker: commands can be
obfuscated beyond what pattern matching sees, and an allowed tool can do
things the hook never inspects. Do not rely on them alone:

- add `permissions.deny` rules for what an agent must never do;
- isolate the operating system: a container or devcontainer (see
  [.devcontainer/devcontainer.json](.devcontainer/devcontainer.json)), a
  separate unprivileged user, and a git worktree per card;
- keep production credentials off the machine, and keep irreversible actions
  behind a human.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use the repository's
private vulnerability reporting ("Security" tab, "Report a vulnerability").
Include the affected file, a minimal input that reproduces the problem (for
the hook: the JSON it receives and the expected verdict), and the impact.

A bypass of the guard hook is welcome as a report: the fix will come with a
test case in `tests/test_guard.sh`.

## Supported versions

Only the latest release receives fixes.
