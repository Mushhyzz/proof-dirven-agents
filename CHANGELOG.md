# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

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
