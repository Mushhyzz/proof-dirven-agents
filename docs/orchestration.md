# Orchestration: many agents, no collisions

> **Status: design.** This page describes the behavior of the upcoming orchestrator script (see the roadmap). Until it ships, you can apply the same rules by hand: they are what makes running agents in parallel safe, with or without a script.

## Goals

1. Several agents work at the same time without overwriting each other.
2. Nothing is marked done without proof.
3. A human can stop everything at any moment, and nothing restarts behind their back.
4. A crash, a reboot or a usage limit loses no work and corrupts no state.

## The queue

Cards live in a queue (a folder of card files, or an issue tracker). Each card has:

- a **priority** from `P0` (drop everything) to `P4` (someday);
- **dependencies** (`Depends on:`), which are other cards that must be done first;
- a **scope**, the paths the card may change;
- a **status**: `todo`, `reserved`, `in-progress`, `review`, `done`, `blocked-env`, `blocked`, or `needs-human`.

The next card picked is the highest-priority `todo` card whose dependencies are all `done` and whose scope doesn't overlap any card currently in progress.

## Card reservation lock

Two agents must never take the same card. Reservation is atomic. The orchestrator creates a lock file per card with an exclusive-create operation (`O_CREAT|O_EXCL`, or `mkdir`, which is atomic) that holds the agent id, the process id, the host and the start time. If the lock already exists, the card is taken. The lock is released only when the card reaches a terminal or waiting status. A lock whose process no longer exists is **stale**, and it is handled by crash recovery (below), never by simply deleting it.

The orchestrator itself runs as a **single instance**. A non-blocking lock on a run file (`flock` on Linux, or an exclusive-create lock file) makes a second launch refuse to start, including dry runs.

## Disjoint scopes and worktrees

- Each agent works in its **own git worktree** on its own branch (`git worktree add .worktrees/<card> -b card/<card>`), so the working trees are physically separate.
- Each worktree gets the card's scope written to `.claude/scope.txt`. The guard hook refuses writes outside that scope, and `scripts/verify.sh` rejects a diff that strays.
- Two cards whose scopes overlap don't run at the same time. That is the queue's job.
- Disjoint files are necessary but not sufficient. **Shared dependencies, API contracts and database migrations** are coupling that doesn't show in file paths. Cards that change a lockfile, a public interface or the schema are serialized (run alone), and their review includes compatibility and rollback.

## STOP file

A file named `STOP` at the repository root means **stop now**.

- The orchestrator checks for it before every card and between steps. Agents in progress finish their current command, save their state, and exit.
- `scripts/preflight.sh` reports BLOCKED while `STOP` exists.
- **STOP is never lifted silently.** No script removes it as a side effect of starting. Only an explicit human action removes it (deleting the file, or an explicit `--lift-stop` option), and that action is logged with the time.

## Preflight

Before an agent spends anything on a card, the orchestrator runs `scripts/preflight.sh`: no STOP file, enough disk, required tools present, and the base test suite green. A red preflight means **the environment is broken, not the card**. The card goes to `blocked-env`, no agent attempt is used up, a single alert is raised, and the card resumes automatically when the preflight passes again. This keeps cards from failing because of a down service or a full disk.

## Usage limits: a global pause, not a failure

When the model provider reports a usage or rate limit (an error result mentioning a limit, a 429, or an "overloaded" status), the orchestrator:

1. puts the current card **back to its previous status**. It isn't failed, and the attempt isn't counted;
2. **pauses the whole run**, not just that agent, because every other agent would hit the same limit;
3. records the reset time if the provider gives one, and resumes after it, or waits for a human if it doesn't.

An error result that has no recognizable outcome is classified as a **tool error**, never as a card failure or a block.

## "Done" rules

A card becomes `done` only when all three are true:

1. **commits exist** on the card's branch (one or more SHAs);
2. **verification is green on those commits**: `VERIFY: PASS` and CI green for the head SHA;
3. **the review verdict is PASS**, from a fresh-context reviewer that saw the card, the diff and the CI output.

The agent's own statement ("done", "all tests pass") counts for nothing on its own. If an agent is cut off (limit, timeout, crash) after committing but before verification and review, the card is **not** done. It resumes at the verify step with its existing commits.

## Resume after a crash

On startup, the orchestrator reconciles its state before taking any new card:

- For each lock whose process is gone, it inspects the worktree. It keeps committed work, saves uncommitted changes as a patch file next to the card, and puts the card back to the step it had reached (`todo` if nothing was committed, `review` if commits exist).
- It writes a short report of what was recovered on every exit, normal or not.
- It never runs `git reset --hard`, `git clean -f` or a forced checkout to "clean up". Recovery keeps work. Throwing work away is a human decision.

## Destructive operations

The orchestrator uses the same rules as the agents. No force-push, no history rewrite, no hard reset, no deleting branches with unmerged work. These are blocked by the guard hook, and it doesn't bypass them.

## What the human sees

- One log line per state change (card, from, to, reason, time).
- A batched list of questions and `needs-human` cards.
- A summary at the end of each run: cards done (with SHAs and verdicts), blocked cards and why, cost, and duration.
