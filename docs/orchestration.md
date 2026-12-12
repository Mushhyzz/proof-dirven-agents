# Orchestration: many agents, no collisions

> **Status: implemented in 0.2** by `scripts/orchestrate.py` (Python 3.11+, standard library only). The rules below are what makes running agents in parallel safe, with or without the script, and you can still apply them by hand. See [Usage](#usage) for the script.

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

Two agents must never take the same card. Reservation is atomic. The orchestrator creates a lock file per card with an exclusive-create operation (`O_CREAT|O_EXCL`, or `mkdir`, which is atomic) that holds the agent id, the process id, the host and the start time. If the lock already exists, the card is taken. The lock is released only when the card reaches a terminal or waiting status. The lock also carries a **heartbeat**: the process running the card rewrites a timestamp in its lock every `lock_heartbeat_seconds` (default 30), and records its start time next to the pid. A lock is **stale** only when its owner is gone:

- same host: the pid is dead, or the pid is alive but belongs to a different process (pid reuse, detected by comparing the recorded process start time: `/proc/<pid>/stat` on Linux, `ps -o lstart=` elsewhere; where neither is readable, the pid check alone applies);
- another host: the pid cannot be checked, so the lock is stale when its heartbeat is older than `lock_stale_minutes` (default 10).

A live process is never stale, however long its card runs. A stale lock is handled by crash recovery (below), never by simply deleting it.

The orchestrator itself runs as a **single instance**. A non-blocking lock on a run file (`flock` on Linux, or an exclusive-create lock file) makes a second launch refuse to start, including dry runs.

## Disjoint scopes and worktrees

- Each agent works in its **own git worktree** on its own branch (`git worktree add .worktrees/<card> -b card/<card>`), so the working trees are physically separate.
- Each worktree gets the card's scope written to `.claude/scope.txt`. The guard hook refuses writes outside that scope, and `scripts/verify.sh` rejects a diff that strays.
- Two cards whose scopes overlap don't run at the same time. That is the queue's job.
- Disjoint files are necessary but not sufficient. **Shared dependencies, API contracts and database migrations** are coupling that doesn't show in file paths. Cards that change a lockfile, a public interface or the schema are serialized (run alone), and their review includes compatibility and rollback.

## STOP file

A file named `STOP` at the repository root means **stop now**.

- The orchestrator checks for it before every card, and each running card checks it **between stages** (after the writer session, after verify). A running card stops at the next stage boundary: it never starts the next stage, it releases its lock and it is left resumable (`review` when it has commits, so that `--resume` restarts at verify; otherwise its previous status). A stage already running is **not killed**: a writer or reviewer session finishes (or hits its timeout) before the card stops. Use the session timeout, not STOP, to bound a stage.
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

- For each lock whose process is gone, it inspects the worktree. It keeps committed work, saves uncommitted tracked changes as a patch file next to the card, saves untracked files as a `tar.gz` next to it (a file over `recover_untracked_max_mb` is skipped and listed in the patch header), and puts the card back to the step it had reached (`todo` if nothing was committed, `review` if commits exist).
- It writes a short report of what was recovered on every exit, normal or not.
- It never runs `git reset --hard`, `git clean -f` or a forced checkout to "clean up". Recovery keeps work. Throwing work away is a human decision.

## Destructive operations

The orchestrator uses the same rules as the agents. No force-push, no history rewrite, no hard reset, no deleting branches with unmerged work. These are blocked by the guard hook, and it doesn't bypass them.

## What the human sees

- One log line per state change (card, from, to, reason, time).
- A batched list of questions and `needs-human` cards.
- A summary at the end of each run: cards done (with SHAs and verdicts), blocked cards and why, cost, and duration.

## Usage

`scripts/orchestrate.py` implements this page. It reads `orchestrate.conf` (key=value, commented) and the cards in `cards/` (format: `templates/card.md`; see `examples/cards/`).

```bash
python3 scripts/orchestrate.py --dry-run            # print the plan, write nothing
python3 scripts/orchestrate.py --parallel 3         # three writers at once
python3 scripts/orchestrate.py --budget 20          # stop starting cards above ~20 USD
touch STOP                                          # no new card starts; running cards stop at the next stage boundary
python3 scripts/orchestrate.py --lift-stop          # the only way the script removes STOP
python3 scripts/orchestrate.py --resume             # re-verify and re-review cards in `review` that have commits
```

What it does, step by step:

1. Takes the single-instance lock (`.orchestrator/run.lock`); a second launch, dry runs included, exits with code 2.
2. Recovers a dead run: stale locks are released, `in-progress` cards go back to `todo` (or to `review` when commits exist), uncommitted tracked changes are saved as `<card>.recovered.patch` and untracked files as `<card>.recovered-untracked.tar.gz` next to the card (a file over `recover_untracked_max_mb` is skipped and listed in the patch header). Nothing is reset or cleaned.
3. Runs `scripts/preflight.sh` once (exit code 3 when red, no card starts).
4. Picks the highest-priority `todo` card, oldest first (`Created` field, else the commit date), whose dependencies are `done` and whose scope doesn't overlap a running card. A card with no declared scope runs alone.
5. Creates the card lock (exclusive create), a worktree `.worktrees/<card>` on branch `card/<card>`, and writes `.claude/scope.txt` there.
6. Starts a headless `writer_cmd` session with a prompt built from the card.
7. Marks the card `done` only if the branch has commits, `verify_cmd` prints `VERIFY: PASS`, and a fresh `reviewer_cmd` session ends with `VERDICT: PASS`. Otherwise the card goes back to `todo` ("to redo": no commits, verify red, verdict CHANGES) or to `review` ("to review": verdict BLOCKED or missing), with the reason appended to the card under `## Orchestrator log`. After `max_attempts` redos it becomes `needs-human`.
8. Writes `.orchestrator/reports/run-<time>.md`: each card, its outcome, commit, cost and reason.

A session that fails with output matching `usage_limit_regex` is a usage limit, not a card failure: the card returns to its previous status, no new card starts, and the run ends cleanly. The budget uses `total_cost_usd` from `claude -p --output-format json`; sessions that print no cost count as zero.

Card profiles: a `Profiles:` field in the card is passed to `verify_cmd` as the `PROFILES` environment variable (see [profiles/](../profiles/README.md)).

Exit codes: 0 clean end (including usage limit or STOP during the run), 2 another instance, 3 preflight red, 4 STOP present at start.

The worktrees and branches are left in place for you to merge; the script never pushes, merges, resets or deletes anything.
