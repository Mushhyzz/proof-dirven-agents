# Security policy

## Scope

This repository is a template: documentation, shell scripts, a Claude Code
hook and configuration. The parts with security relevance are:

- `.claude/hooks/guard.sh`: a safety net that refuses some dangerous actions;
- `.claude/settings.json`: permission rules;
- `scripts/verify.sh` and `.gitleaks.toml`: secret detection.

## What the guard hook is and is not

The guard hook and the permission rules reduce the impact of **mistakes** by
an agent (a destructive git command, reading a `.env` file, writing outside
the card's scope). They are **not a sandbox** and do not stop a determined
attacker: commands can be obfuscated beyond what pattern matching sees. For
real isolation, run agents in a container or as a separate user, with no
production credentials on the machine, and keep irreversible actions behind
a human.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use the repository's
private vulnerability reporting ("Security" tab, "Report a vulnerability").
Include the affected file, a minimal input that reproduces the problem (for
the hook: the JSON it receives and the expected verdict), and the impact.

A bypass of the guard hook is welcome as a report: the fix will come with a
test case in `tests/test_guard.sh`.

## Supported versions

Only the latest release receives fixes.
