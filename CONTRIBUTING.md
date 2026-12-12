# Contributing

Thank you for helping. This project applies its own method to itself: a
change comes as a card, with proof.

## Before you start

- For anything beyond a typo, open an issue first (bug or method change) so
  the scope can be agreed.
- Changes to the method itself (a new rule, step or layer) need a reason
  observed in practice and, where possible, eval results showing the gain.
  The method must not become more complex than the software it builds.

## Making a change

1. Fork, then create a branch: `git checkout -b <type>/<short-name>`.
2. If you change behavior (the hook, a script), write the test first and
   show it failing on an assertion. Hook changes need a case in
   `tests/test_guard.sh`.
3. Run the checks:
   ```bash
   ./scripts/verify.sh
   bash tests/test_guard.sh
   shellcheck scripts/*.sh tests/*.sh .claude/hooks/*.sh docs/assets/build.sh
   ```
4. If you change a diagram, edit `docs/assets/src/*.typ` and run
   `docs/assets/build.sh` (Typst 0.13 or later and the Inter font). Look at
   the rendered PNGs before committing.
5. Keep commits small, one topic each, with [Conventional Commits](https://www.conventionalcommits.org/)
   messages. Update `CHANGELOG.md` under `Unreleased`.
6. Open a pull request with the proof: the commands you ran and their output.

## Style

- English for code, docs and commit messages (the French README is kept in
  sync with the English one).
- Plain, precise prose. No claims you cannot back with a source or a
  measurement.
- Shell scripts: `set -euo pipefail`, shellcheck-clean.

## Maintainers

- Keep "Template repository" enabled in the repository settings so that
  **Use this template** stays available.
- Pin any third-party CI action by full commit SHA if one is ever added.
