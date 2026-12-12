# Adoption path

![Adoption path](assets/adoption.svg)

About a week and a half for a new project, in this order. Each stage has a proof that it is really in place. Don't move on until you have it.

## Day 1: Foundation

**Git from line one.**
- `git init`, first commit, push to a private remote, or at least set up a backup on another disk.
- `.gitignore` covers `.env*`, `secrets/` and key files (this template's does).
- Proof: `git log` shows the first commit; you restored the backup into an empty folder once.

**Pinned environment.**
- Pin the language versions (`.tool-versions`, `.nvmrc`, `pyproject.toml`, a container file) and commit the lockfiles.
- Proof: a fresh clone builds and runs the tests with one documented command.

## Day 2: Instructions and guards

**Instructions.**
- Fill in `CLAUDE.md`: what the project is, the commands, the non-negotiables. Stay under about 60 lines.
- Review `.claude/settings.json`. Allow the read-only commands you use all the time and keep the deny list.
- Enable only the MCP servers the project needs.
- Proof: a new session can explain the project and run the tests using only `CLAUDE.md`.

**Guard hooks.**
- Keep `.claude/hooks/guard.sh` wired in. Adapt it if your project has other dangerous commands (a deploy CLI, a database drop).
- Proof: `bash tests/test_guard.sh` is green, and you have added a test for each rule you added.

## Day 3: The loop on a real card

- Take a real, small card with behavior to change. Write it with `templates/card.md`.
- Run the loop: spec, plan, **red test** (paste the assertion failure), code, `scripts/verify.sh`, then the `reviewer` agent in a fresh session.
- Proof: the card has a red output, `VERIFY: PASS`, commits and `VERDICT: PASS`.
- Expect friction. Note what was slow or unclear. That is the input for step 10, *Learn*.

## Week 2: Parallel work

- Move recurring procedures into skills, and use subagents to keep large searches out of the main context.
- Run two cards at once in **separate worktrees**, each with its own `.claude/scope.txt`.
- Agree on the `STOP` file convention, and check that `scripts/preflight.sh` blocks while it exists.
- Proof: two cards finished at the same time, no file touched by both, both reviewed.

## Week 2: Measurement

- Write 5 to 10 evals in `evals/` from real cards (see [measuring.md](measuring.md)).
- Run them once on the current method and record the baseline: first-pass success, cost per task, human recovery time.
- Proof: a dated baseline table. From now on, a change to the method is kept only if the table supports it.

## Adopting on an existing project

The order is the same, but start with the scope:

1. Add `.claude/`, `scripts/` and `tests/test_guard.sh` from this template. Merge `settings.json` with yours.
2. Put a `CLAUDE.md` only in the folders where agents will work first.
3. Start with `TDD: yes` cards in well-tested areas, where a red test is cheap.
4. Build the evals from the last few months' real bugs. They are your best reference tasks.
