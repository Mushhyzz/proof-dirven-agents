# <project name>

<One sentence: what this software does and for whom.>

## Stack and commands
- Language / framework: <e.g. TypeScript 5 + Node 22 | Python 3.12 + FastAPI>
- Install: `<install command>`
- Run: `<run command>`
- Tests (targeted): `<command for one file or folder>`
- Tests (full): `<full suite command>`
- Before saying a change is ready: `./scripts/verify.sh` must print `VERIFY: PASS`.

## Layout
- `<src/>`: <what lives here>
- `<tests/>`: <test conventions>
- Folder-specific rules live in that folder's `CLAUDE.md`. Read it before editing there.

## How we work (proof over claims)
- Work one card at a time (`templates/card.md`). Stay inside its scope; if
  `.claude/scope.txt` exists, it is enforced.
- For behavior changes, write the test first and run it. It must fail on an
  assertion, not on an import or configuration error. Paste the failing line.
- Make the smallest change that turns it green.
- Report evidence, not conclusions: the command you ran and its real output.
  Never write "tests pass" without the output that shows it.
- After two failed attempts at the same step, stop, write the cause in the
  card, and ask for a fresh start instead of patching further.
- Review is done by the `reviewer` agent in a fresh context; do not review
  your own change.
- Small commits, one topic each, messages that say why (`test:`, `feat:`, `fix:`).

## Never
- Force-push, `git reset --hard`, `git clean -f`, rewrite shared history.
- Read or print secrets (`.env*`, `secrets/`, keys). Ask the human for variable names.
- Deploy, delete data, spend money or change permissions/hooks: ask the human.
- Remove or bypass the `STOP` file, the guard hook or a failing check.

## Decisions
- Recorded in `DECISIONS.md` (see `templates/`). Do not reopen a recorded
  decision; propose a new one with a reason.

## Project-specific rules
<!-- Add a rule here only after the same problem happened twice, and say why.
     Prefer the most local place: a folder CLAUDE.md, a skill, or a check. -->
- <rule> (because <observed cause>)
