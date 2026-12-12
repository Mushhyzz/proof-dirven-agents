# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.4.0] - 2026-12-12

### Added
- `profiles/`: optional add-ons per card (saas, security, frontend, ai-agents,
  infrastructure), each with Definition of Done items, verify checks, card
  additions and evals to add. `profiles/README.md` explains how to enable them
  without imposing every control on every task.
- `Profiles:` field in `templates/card.md`; `scripts/verify.sh` runs
  `[profile] label | command` lines of `verify.conf` only for enabled profiles
  (`--profiles`, `PROFILES` env, or a `PROFILES=` line); the orchestrator passes
  the card's profiles to verify. `tests/test_verify.py`.
- `.devcontainer/devcontainer.json`: a minimal isolation example.
- Eval comparison table shows the sample standard deviation of cost and time.
- Recovery saves untracked file contents as `<card>.recovered-untracked.tar.gz`
  (`recover_untracked_max_mb`, files over the cap are skipped and listed).

### Changed
- STOP is now checked by running cards between stages (after the writer, after
  verify): they stop at the next stage boundary and stay resumable. A stage
  already running is not killed. `docs/orchestration.md` agrees with the code.
- Locks carry a heartbeat and the process start time. A lock is stale when its
  process is gone (pid dead or reused on the same host) or, for another host,
  when its heartbeat is older than `lock_stale_minutes`. A live process is never
  stale because of age. `lock_stale_hours` is replaced by `lock_stale_minutes`
  and `lock_heartbeat_seconds`.
- The guard hook is documented as a first barrier, not a sandbox (README,
  SECURITY.md, FAQ, layers), with `permissions.deny` and OS isolation advised.
- `docs/loop.md` states the red-test commit policy: the recorded RED proof
  counts, and test and implementation may land in one green commit.
- `docs/measuring.md` and `evals/README.md`: three repeats is a starting
  threshold, not statistical proof; trade-offs and variance reporting.

## [0.3.0] - 2026-12-12

### Added
- `scripts/evals.py`: the eval runner (Python 3.11+, standard library only).
  `run` replays evals in temporary detached worktrees (k repetitions, fresh
  writer session, timeout and budget, graders as shell commands) and appends
  JSON lines to `evals/results/<label>.jsonl`; `compare A B` writes a markdown
  table with per-eval and overall success, cost, duration, deltas and a
  keep / reject / inconclusive verdict; `--dry-run` writes nothing.
- `evals.conf` and `tests/test_evals.py` (fake agent, temp git repo).

### Changed
- `templates/eval.md` and `evals/E-01-example.md` gain a fenced `eval` block
  (base, timeout, repeat, graders) that the runner reads.
- `evals/README.md` and `docs/measuring.md` document the runner; the by-hand
  method stays as a fallback. Both READMEs list the runner in 0.3.

## [0.2.0] - 2026-12-12

### Added
- `scripts/orchestrate.py`: the orchestrator (Python 3.11+, standard library
  only). Card queue by priority then age with dependencies, one lock per card,
  one git worktree per running card, disjoint scopes, parallel headless
  writers, a proof gate (commits, `VERIFY: PASS`, fresh reviewer
  `VERDICT: PASS`), STOP file with `--lift-stop`, usage-limit pause, crash
  recovery, single instance, `--dry-run`, `--budget`, one report per run.
- `orchestrate.conf`, `examples/cards/`, and `tests/test_orchestrate.py` with a
  fake agent in `tests/fixtures/`.
- CI runs the Python tests.

### Changed
- `docs/orchestration.md` documents the script (usage section); both READMEs
  list the orchestrator in 0.2.

## [0.1.0] - 2026-12-12

### Added
- The method: ten-step loop, six layers, six golden rules, adoption path
  (`docs/`, one-page `docs/method.pdf`, diagrams built with Typst).
- `CLAUDE.md` template and a per-folder example.
- `.claude/settings.json` with allow/deny permissions and the PreToolUse guard
  hook `.claude/hooks/guard.sh` (destructive git, `rm -r/-f` outside the
  project, download piped to a shell, secret files, writes outside
  `.claude/scope.txt`), with `tests/test_guard.sh`.
- Skills `spec`, `red-test`, `verify`, `review-two-pass`; agents `reviewer`
  and `architect`.
- `scripts/preflight.sh` and `scripts/verify.sh`, configurable through
  `scripts/preflight.conf` and `scripts/verify.conf`.
- Templates for cards, decision records, the decision log and evals; an
  example eval.
- CI without third-party actions: shellcheck, guard tests, settings
  validation, secret scan.
