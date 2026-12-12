#!/usr/bin/env python3
"""Orchestrator: runs a queue of cards with several headless agent sessions.

Implements docs/orchestration.md with the Python standard library only.

  - queue: card files (templates/card.md) in a folder; highest priority first,
    then oldest; a card waits for its dependencies
  - one lock file per card, one git worktree per running card, disjoint scopes
  - N writers in parallel, each a headless session built from the card
  - "done" needs commits, `VERIFY: PASS` from scripts/verify.sh, and a
    `VERDICT: PASS` from a fresh reviewer session
  - STOP file, usage-limit pause, crash recovery, single instance
  - one markdown report per run

Usage: scripts/orchestrate.py [--parallel N] [--budget USD] [--dry-run]
                              [--lift-stop] [--resume] [--config FILE] [--root DIR]
Exit codes: 0 run ended cleanly (also after a usage limit or a STOP during the
run), 2 another instance runs, 3 preflight red, 4 STOP present at start.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tarfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULTS = {
    "cards_dir": "cards",
    "base_branch": "main",
    "branch_prefix": "card/",
    "worktrees_dir": ".worktrees",
    "state_dir": ".orchestrator",
    "writer_cmd": "claude -p --output-format json --permission-mode acceptEdits",
    "reviewer_cmd": "claude -p --output-format json --allowedTools Read,Grep,Glob,Bash",
    "verify_cmd": "scripts/verify.sh",
    "preflight_cmd": "",
    "usage_limit_regex": r"usage limit|rate[ _-]?limit|overloaded|\b429\b|limit will reset",
    "lock_stale_minutes": "10",
    "lock_heartbeat_seconds": "30",
    "recover_untracked_max_mb": "5",
    "session_timeout_minutes": "60",
    "parallel": "1",
    "max_attempts": "2",
}

WAITING = "review"
CARD_LOCK = threading.Lock()  # serializes card file edits
GIT_LOCK = threading.Lock()  # serializes worktree creation (git index locks)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_conf(path: Path) -> dict:
    conf = dict(DEFAULTS)
    if path.is_file():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            conf[key.strip()] = value.strip()
    return conf


# ---------------------------------------------------------------- cards

def _field_re(name: str) -> re.Pattern:
    return re.compile(rf"^(\|\s*{name}\s*\|)\s*(.*?)\s*\|?\s*$|^({name}:)\s*(.*)$", re.I | re.M)


def _clean(value: str) -> str:
    return re.sub(r"<!--.*?-->", "", value).strip()


def get_field(text: str, name: str) -> str:
    m = _field_re(name).search(text)
    if not m:
        return ""
    return _clean(m.group(2) if m.group(1) else m.group(4))


def parse_card(path: Path) -> dict:
    text = path.read_text()
    title = re.search(r"^#\s+(\S+?):", text, re.M)
    card_id = title.group(1) if title else path.stem
    status = (get_field(text, "Status").split() or ["todo"])[0].lower()
    prio = re.search(r"P([0-4])", get_field(text, "Priority"))
    deps = [
        d for d in re.split(r"[,\s]+", get_field(text, "Depends on"))
        if d and d.lower() not in ("none", "-", "n/a") and not d.startswith("<")
    ]
    return {
        "id": card_id,
        "path": path,
        "text": text,
        "status": status,
        "priority": int(prio.group(1)) if prio else 2,
        "depends": deps,
        "profiles": [x for x in re.split(r"[,\s]+", get_field(text, "Profiles").lower())
                     if x and x not in ("none", "-", "n/a") and not x.startswith("<")],
        "scope": parse_scope(text),
        "created": created_epoch(path, get_field(text, "Created")),
    }


def parse_scope(text: str) -> list[str]:
    section = re.search(r"^##\s+Scope\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if not section:
        return []
    block = re.search(r"```[^\n]*\n(.*?)```", section.group(1), re.S)
    if not block:
        return []
    out = []
    for line in block.group(1).splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "<" not in line:
            out.append(line)
    return out


def created_epoch(path: Path, declared: str) -> float:
    if declared:
        try:
            dt = datetime.fromisoformat(declared)
            return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()
        except ValueError:
            pass
    try:
        out = subprocess.run(
            ["git", "log", "--diff-filter=A", "--format=%ct", "--", path.name],
            cwd=path.parent, capture_output=True, text=True, timeout=30,
        ).stdout.split()
        if out:
            return float(out[-1])
    except (OSError, subprocess.SubprocessError):
        pass
    return path.stat().st_mtime


def set_status(path: Path, status: str) -> None:
    with CARD_LOCK:
        text = path.read_text()
        pat = _field_re("Status")

        def sub(m: re.Match) -> str:
            return f"{m.group(1)} {status} |" if m.group(1) else f"{m.group(3)} {status}"

        if pat.search(text):
            text = pat.sub(sub, text, count=1)
        else:
            text = re.sub(r"^(#[^\n]*\n)", rf"\1\nStatus: {status}\n", text, count=1) or text
        path.write_text(text)


def append_log(path: Path, outcome: str, reason: str) -> None:
    with CARD_LOCK:
        text = path.read_text()
        if "## Orchestrator log" not in text:
            text = text.rstrip("\n") + "\n\n## Orchestrator log\n\n"
        text = text.rstrip("\n") + f"\n- {now_iso()} orchestrator: {outcome} - {reason}\n"
        path.write_text(text)


def scope_prefix(pattern: str) -> str:
    m = re.search(r"[*?\[]", pattern)
    return pattern[: m.start()] if m else pattern


def scopes_overlap(a: list[str], b: list[str]) -> bool:
    """Conservative: an empty scope overlaps everything (the card runs alone)."""
    if not a or not b:
        return True
    for x in a:
        for y in b:
            px, py = scope_prefix(x), scope_prefix(y)
            if px.startswith(py) or py.startswith(px):
                return True
    return False


# ---------------------------------------------------------------- git

def git(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def commits_ahead(root: Path, base: str, branch: str) -> int:
    if git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], root).returncode != 0:
        return 0
    out = git(["rev-list", "--count", f"{base}..{branch}"], root).stdout.strip()
    return int(out) if out.isdigit() else 0


# ---------------------------------------------------------------- locks

def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def read_lock(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def process_start(pid: int) -> str:
    """Start time of a process as an opaque string, or "" when it cannot be read.

    Used with the pid to tell the original process from an unrelated one that
    got the same pid later. Linux reads /proc/<pid>/stat, other systems use
    `ps -o lstart=`. When neither works the pid check alone applies.
    """
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
        return "proc:" + raw.rsplit(")", 1)[1].split()[19]  # field 22, starttime
    except (OSError, IndexError):
        pass
    try:
        p = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=5)
        return "ps:" + " ".join(p.stdout.split()) if p.returncode == 0 and p.stdout.strip() else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def same_process_alive(data: dict) -> bool:
    """True when the pid in a lock is alive here and is still the process that took the lock."""
    pid = int(data.get("pid", 0))
    if not pid_alive(pid):
        return False
    recorded = data.get("pstart", "")
    current = process_start(pid) if recorded else ""
    return not (recorded and current and recorded != current)


def lock_is_stale(path: Path, stale_minutes: float) -> bool:
    """A lock is stale when its owner is gone, never just because it is old.

    Same host: stale when the pid is dead or belongs to another process now
    (pid reuse). A live owner is never stale, however long it runs.
    Other host: the pid cannot be checked, so stale when the heartbeat is older
    than stale_minutes. Unreadable locks are stale.
    """
    data = read_lock(path)
    if data is None:
        return True
    if data.get("host") == socket.gethostname():
        return not same_process_alive(data)
    beat = float(data.get("heartbeat", data.get("started", 0)))
    return time.time() - beat > stale_minutes * 60


def touch_heartbeat(path: Path) -> None:
    """Refresh the heartbeat of a lock this process owns (atomic replace; no-op if gone)."""
    data = read_lock(path)
    if data is None:
        return
    data["heartbeat"] = time.time()
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data))
    os.replace(tmp, path)


def create_lock(path: Path, card: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    now = time.time()
    with os.fdopen(fd, "w") as f:
        json.dump({"card": card, "pid": os.getpid(), "host": socket.gethostname(),
                   "pstart": process_start(os.getpid()),
                   "started": now, "heartbeat": now, "at": now_iso()}, f)
    return True


# ---------------------------------------------------------------- sessions

def run_session(cmd: str, prompt: str, cwd: Path, env: dict, timeout_s: float) -> dict:
    """Run one headless session. Returns text, cost, error flag and exit code."""
    full_env = {**os.environ, **env}
    try:
        p = subprocess.run(shlex.split(cmd), input=prompt, cwd=cwd, env=full_env,
                           capture_output=True, text=True, timeout=timeout_s)
        rc, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        rc, out, err, timed_out = -1, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", True
    except OSError as e:
        rc, out, err, timed_out = 127, "", str(e), False
    text, cost, is_error = out, 0.0, rc != 0
    try:
        data = json.loads(out)
        if isinstance(data, dict):
            text = str(data.get("result", out))
            cost = float(data.get("total_cost_usd") or data.get("cost_usd") or 0.0)
            is_error = is_error or bool(data.get("is_error"))
    except (ValueError, TypeError):
        pass
    return {"rc": rc, "text": text, "raw": out + "\n" + err, "cost": cost,
            "error": is_error, "timeout": timed_out}


WRITER_PROMPT = """You are the writer for one card. Work only on this card.

Rules:
- Follow CLAUDE.md and the ten-step loop in docs/loop.md (test first, then code).
- Change only the paths listed in the card's Scope (also in .claude/scope.txt).
- Commit your work on the current branch with clear messages. Do not push.
- Run scripts/verify.sh before you finish. Do not edit the card status, the
  queue, the STOP file or anything under the orchestrator state folder.
- Your own statement of success counts for nothing: a reviewer will check.

Base branch: {base}

--- CARD {card_id} ---
{card_text}
"""

REVIEWER_PROMPT = """You are a fresh-context reviewer. You did not write this change.
Read .claude/agents/reviewer.md and follow it exactly: two passes, run
`{verify_cmd} --base {base}` yourself, inspect `git diff {base}...HEAD`.
Do not edit files or commit. Your last line must be exactly one of:
VERDICT: PASS
VERDICT: CHANGES
VERDICT: BLOCKED

--- CARD {card_id} ---
{card_text}

--- VERIFY OUTPUT (from the orchestrator) ---
{verify_out}
"""


class Orchestrator:
    def __init__(self, root: Path, conf: dict, args: argparse.Namespace):
        self.root = root
        self.conf = conf
        self.args = args
        self.cards_dir = root / conf["cards_dir"]
        self.state = root / conf["state_dir"]
        self.worktrees = root / conf["worktrees_dir"]
        self.base = conf["base_branch"]
        self.parallel = args.parallel or int(conf["parallel"])
        self.limit_re = re.compile(conf["usage_limit_regex"], re.I)
        self.stale_m = float(conf["lock_stale_minutes"])
        self.beat_s = float(conf["lock_heartbeat_seconds"])
        self.untracked_cap = int(float(conf["recover_untracked_max_mb"]) * 1024 * 1024)
        self.timeout_s = float(conf["session_timeout_minutes"]) * 60
        self.max_attempts = int(conf["max_attempts"])
        self.results: list[dict] = []
        self.recovered: list[str] = []
        self.spent = 0.0
        self.limit_hit = threading.Event()
        self.started_at = now_iso()
        self.stop_reason = ""
        self.stat_lock = threading.Lock()

    # -- output
    def log(self, msg: str) -> None:
        line = f"{now_iso()} {msg}"
        print(line, flush=True)
        if not self.args.dry_run:
            self.state.mkdir(parents=True, exist_ok=True)
            with self.state.joinpath("orchestrate.log").open("a") as f:
                f.write(line + "\n")

    def transition(self, card: dict, new: str, reason: str) -> None:
        self.log(f"{card['id']}: {card['status']} -> {new}: {reason}")
        card["status"] = new

    # -- queue
    def load_cards(self) -> list[dict]:
        if not self.cards_dir.is_dir():
            return []
        return [parse_card(p) for p in sorted(self.cards_dir.glob("*.md"))]

    def lock_path(self, card_id: str) -> Path:
        return self.state / "locks" / f"{safe(card_id)}.lock"

    def eligible(self, cards: list[dict], running: list[dict], attempted: set) -> list[tuple[dict, str]]:
        """Return (card, skip_reason); a card with an empty reason can start."""
        done = {c["id"] for c in cards if c["status"] == "done"}
        out = []
        for c in cards:
            ok_status = c["status"] == "todo" or (
                self.args.resume and c["status"] == WAITING and self.has_commits(c))
            if not ok_status or c["id"] in attempted:
                continue
            lock = self.lock_path(c["id"])
            if lock.exists() and not lock_is_stale(lock, self.stale_m):
                out.append((c, "locked"))
            elif [d for d in c["depends"] if d not in done]:
                out.append((c, "waiting for " + ", ".join(d for d in c["depends"] if d not in done)))
            elif any(scopes_overlap(c["scope"], r["scope"]) for r in running):
                out.append((c, "scope overlaps a running card"))
            else:
                out.append((c, ""))
        out.sort(key=lambda t: (t[0]["priority"], t[0]["created"], t[0]["id"]))
        return out

    def has_commits(self, card: dict) -> bool:
        return commits_ahead(self.root, self.base, self.conf["branch_prefix"] + card["id"]) > 0

    # -- recovery
    def recover(self) -> None:
        cards = {c["id"]: c for c in self.load_cards()}
        locks = sorted((self.state / "locks").glob("*.lock")) if (self.state / "locks").is_dir() else []
        for lock in locks:
            data = read_lock(lock) or {}
            if not lock_is_stale(lock, self.stale_m):
                continue
            card = cards.get(data.get("card", ""))
            if card is None:
                lock.unlink(missing_ok=True)
                continue
            self.recover_card(card)
            lock.unlink(missing_ok=True)
        for card in cards.values():
            if card["status"] == "in-progress" and not self.lock_path(card["id"]).exists():
                self.recover_card(card)

    def recover_card(self, card: dict) -> None:
        wt = self.worktrees / safe(card["id"])
        if wt.is_dir():
            diff = git(["diff", "HEAD"], wt).stdout
            untracked = git(["ls-files", "--others", "--exclude-standard", "-z"], wt).stdout.split("\0")
            untracked = [u for u in untracked if u]
            if diff.strip() or untracked:
                patch = card["path"].with_suffix(".recovered.patch")
                kept, skipped = [], []
                for u in untracked:
                    f = wt / u
                    ok = f.is_file() and not f.is_symlink() and f.stat().st_size <= self.untracked_cap
                    (kept if ok else skipped).append(u)
                if kept:
                    with tarfile.open(card["path"].with_suffix(".recovered-untracked.tar.gz"), "w:gz") as t:
                        for u in kept:
                            t.add(wt / u, arcname=u, recursive=False)
                header = "".join(f"# untracked saved in {card['path'].stem}.recovered-untracked.tar.gz: {u}\n" for u in kept)
                header += "".join(f"# untracked skipped (over cap): {u}\n" for u in skipped)
                patch.write_text(header + diff)
        new = WAITING if self.has_commits(card) else "todo"
        reason = "recovered after a dead run; kept committed work, no reset"
        append_log(card["path"], f"recovered to {new}", reason)
        set_status(card["path"], new)
        self.transition(card, new, reason)
        self.recovered.append(f"{card['id']} -> {new}")

    # -- one card, start to end (runs in a worker thread)
    def work(self, card: dict, previous: str) -> dict:
        t0 = time.time()
        res = {"id": card["id"], "outcome": "error", "reason": "", "sha": "", "cost": 0.0, "secs": 0}
        branch = self.conf["branch_prefix"] + card["id"]
        beat_stop = threading.Event()
        beat = threading.Thread(target=self.heartbeat, args=(self.lock_path(card["id"]), beat_stop), daemon=True)
        beat.start()
        try:
            wt = self.prepare_worktree(card, branch)
            resumed = previous == WAITING
            if not resumed:
                w = self.session("writer", self.conf["writer_cmd"], card, wt, res,
                                 WRITER_PROMPT.format(base=self.base, card_id=card["id"], card_text=card["text"]))
                if self.is_limit(w):
                    return self.give_back(card, previous, res, "usage limit reached during the writer session")
                if w["timeout"]:
                    return self.finish(card, res, "redo", "writer session timed out")
            if self.stop_file():
                return self.stop_card(card, previous, res, "after the writer")
            ahead = commits_ahead(self.root, self.base, branch)
            if ahead == 0:
                return self.finish(card, res, "redo", "the session produced no commits")
            res["sha"] = git(["rev-parse", "--short", "HEAD"], wt).stdout.strip()
            ver = self.run_verify(wt, card)
            if "VERIFY: PASS" not in ver["out"] or ver["rc"] != 0:
                tail = " | ".join([l for l in ver["out"].splitlines() if l.strip()][-4:])
                return self.finish(card, res, "redo", f"verify did not print VERIFY: PASS ({tail})")
            if self.stop_file():
                return self.stop_card(card, previous, res, "after verify")
            r = self.session("reviewer", self.conf["reviewer_cmd"], card, wt, res,
                             REVIEWER_PROMPT.format(base=self.base, card_id=card["id"], card_text=card["text"],
                                                    verify_cmd=self.conf["verify_cmd"],
                                                    verify_out=ver["out"][-3000:]))
            if self.is_limit(r):
                return self.give_back(card, previous, res, "usage limit reached during the reviewer session")
            verdicts = re.findall(r"^\s*VERDICT:\s*(PASS|CHANGES|BLOCKED)\b", r["text"], re.M)
            verdict = verdicts[-1] if verdicts else ""
            if verdict == "PASS":
                return self.finish(card, res, "done", f"commits {ahead}, VERIFY: PASS, VERDICT: PASS")
            if verdict == "CHANGES":
                return self.finish(card, res, "redo", "reviewer verdict CHANGES: " + self.findings(r["text"]))
            if verdict == "BLOCKED":
                return self.finish(card, res, "review", "reviewer verdict BLOCKED: " + self.findings(r["text"]))
            return self.finish(card, res, "review", "no VERDICT line from the reviewer")
        except Exception as e:  # never leave a card in-progress or a lock behind
            return self.finish(card, res, "review", f"orchestrator error: {e!r}")
        finally:
            res["secs"] = int(time.time() - t0)
            beat_stop.set()
            beat.join(timeout=5)
            self.lock_path(card["id"]).unlink(missing_ok=True)

    @staticmethod
    def findings(text: str) -> str:
        lines = [l.strip() for l in text.splitlines() if re.match(r"\s*\d+\.\s*\[", l)]
        return " ".join(lines)[:400] or "see reviewer output"

    def session(self, role: str, cmd: str, card: dict, cwd: Path, res: dict, prompt: str) -> dict:
        env = {"ORCH_ROLE": role, "ORCH_CARD": card["id"], "ORCH_ROOT": str(self.root)}
        out = run_session(cmd, prompt, cwd, env, self.timeout_s)
        with self.stat_lock:
            self.spent += out["cost"]
        res["cost"] += out["cost"]
        return out

    def is_limit(self, out: dict) -> bool:
        return (out["error"] or out["timeout"]) and bool(self.limit_re.search(out["raw"]))

    def run_verify(self, wt: Path, card: dict) -> dict:
        env = {**os.environ, "PROFILES": ",".join(card["profiles"])}  # per-card profiles, see profiles/README.md
        try:
            p = subprocess.run(shlex.split(self.conf["verify_cmd"]) + ["--base", self.base], cwd=wt, env=env,
                               capture_output=True, text=True, timeout=self.timeout_s)
            return {"rc": p.returncode, "out": p.stdout + p.stderr}
        except (OSError, subprocess.SubprocessError) as e:
            return {"rc": 127, "out": f"verify could not run: {e}"}

    def prepare_worktree(self, card: dict, branch: str) -> Path:
        wt = self.worktrees / safe(card["id"])
        if not wt.is_dir():
            with GIT_LOCK:
                self.worktrees.mkdir(parents=True, exist_ok=True)
                exists = git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], self.root).returncode == 0
                args = ["worktree", "add", str(wt)] + ([branch] if exists else ["-b", branch, self.base])
                p = git(args, self.root)
                if p.returncode != 0:
                    raise RuntimeError("git worktree add failed: " + p.stderr.strip())
        (wt / ".claude").mkdir(exist_ok=True)
        (wt / ".claude" / "scope.txt").write_text("\n".join(card["scope"]) + "\n")
        return wt

    def finish(self, card: dict, res: dict, outcome: str, reason: str) -> dict:
        if outcome == "redo":
            attempts = card["text"].count("orchestrator: redo") + 1
            if attempts >= self.max_attempts:
                outcome, reason = "needs-human", f"{reason} (attempt {attempts} of {self.max_attempts})"
        status = {"done": "done", "redo": "todo", "review": WAITING, "needs-human": "needs-human"}[outcome]
        res["outcome"], res["reason"] = outcome, reason
        append_log(card["path"], outcome, reason)
        set_status(card["path"], status)
        self.transition(card, status, reason)
        return res

    def heartbeat(self, lock: Path, stop: threading.Event) -> None:
        while not stop.wait(self.beat_s):
            try:
                touch_heartbeat(lock)
            except OSError:
                pass  # a missed beat is harmless; the next one retries

    def stop_file(self) -> bool:
        return (self.root / "STOP").exists()

    def stop_card(self, card: dict, previous: str, res: dict, where: str) -> dict:
        """STOP seen between stages: park the card where a later run can resume it.

        Commits exist -> `review` (resume at verify). Otherwise back to its previous status.
        Nothing is killed mid-stage, nothing is reset, and STOP is left in place.
        """
        branch = self.conf["branch_prefix"] + card["id"]
        status = WAITING if commits_ahead(self.root, self.base, branch) > 0 else previous
        reason = f"STOP file seen {where}; stopped at the stage boundary, resumable"
        res["outcome"], res["reason"] = "stopped (STOP)", reason
        append_log(card["path"], "stopped", reason)
        set_status(card["path"], status)
        self.transition(card, status, reason)
        self.stop_reason = self.stop_reason or "STOP file present"
        return res

    def give_back(self, card: dict, previous: str, res: dict, reason: str) -> dict:
        self.limit_hit.set()
        res["outcome"], res["reason"] = "paused (usage limit)", reason
        append_log(card["path"], "paused", reason + "; attempt not counted")
        set_status(card["path"], previous)
        self.transition(card, previous, reason)
        return res

    # -- the run
    def stop_now(self) -> str:
        if (self.root / "STOP").exists():
            return "STOP file present"
        if self.limit_hit.is_set():
            return "usage limit reached"
        if self.args.budget is not None and self.spent >= self.args.budget:
            return f"budget {self.args.budget} reached (spent {self.spent:.2f})"
        return ""

    def plan(self) -> int:
        cards = self.load_cards()
        print(f"dry run: {len(cards)} card(s) in {self.conf['cards_dir']}, parallel {self.parallel}")
        running: list[dict] = []
        for c, why in self.eligible(cards, [], set()):
            if why == "" and len(running) < self.parallel and not any(
                    scopes_overlap(c["scope"], r["scope"]) for r in running):
                running.append(c)
        print("would start first:")
        for c in running:
            print(f"  {c['id']} (P{c['priority']}) scope: {', '.join(c['scope']) or 'none declared'}")
        if not running:
            print("  nothing")
        print("others:")
        for c in cards:
            if c in running:
                continue
            reason = "status " + c["status"]
            if c["status"] == "todo":
                reason = next((w for cc, w in self.eligible(cards, [], set()) if cc is c and w), "queued behind the first wave")
            print(f"  {c['id']}: {reason}")
        print("nothing written")
        return 0

    def run(self) -> int:
        if self.args.dry_run:
            return self.plan()
        self.state.mkdir(parents=True, exist_ok=True)
        code = 0
        try:
            if (self.root / "STOP").exists():
                if self.args.lift_stop:
                    (self.root / "STOP").unlink()
                    self.log("STOP lifted by --lift-stop")
                else:
                    self.stop_reason = "STOP file present at start; nothing started (use --lift-stop)"
                    self.log(self.stop_reason)
                    return 4
            self.recover()
            pre = self.conf["preflight_cmd"] or ("scripts/preflight.sh" if (self.root / "scripts/preflight.sh").is_file() else "")
            if pre:
                p = subprocess.run(shlex.split(pre), cwd=self.root, capture_output=True, text=True)
                if p.returncode != 0:
                    self.stop_reason = "preflight red: the environment is blocked, not the cards"
                    self.log(self.stop_reason + " | " + " | ".join(p.stdout.strip().splitlines()[-3:]))
                    return 3
            self.loop()
        finally:
            self.write_report()
        return code

    def loop(self) -> None:
        attempted: set = set()
        running: dict[cf.Future, dict] = {}
        with cf.ThreadPoolExecutor(max_workers=self.parallel) as pool:
            while True:
                reason = self.stop_now()
                if reason:
                    self.stop_reason = self.stop_reason or reason
                else:
                    while len(running) < self.parallel:
                        nxt = [c for c, why in self.eligible(self.load_cards(), list(running.values()), attempted) if not why]
                        if not nxt:
                            break
                        card = nxt[0]
                        if not create_lock(self.lock_path(card["id"]), card["id"]):
                            attempted.add(card["id"])
                            continue
                        attempted.add(card["id"])
                        previous = card["status"]
                        set_status(card["path"], "in-progress")
                        self.transition(card, "in-progress", "started")
                        running[pool.submit(self.work, card, previous)] = card
                if not running:
                    break
                done, _ = cf.wait(running, return_when=cf.FIRST_COMPLETED)
                for fut in done:
                    running.pop(fut)
                    self.results.append(fut.result())
        self.stop_reason = self.stop_reason or "queue empty"

    def write_report(self) -> None:
        rdir = self.state / "reports"
        rdir.mkdir(parents=True, exist_ok=True)
        stamp = re.sub(r"[-:]", "", self.started_at)
        lines = [f"# Orchestrator run {self.started_at}", "",
                 f"- ended: {now_iso()}",
                 f"- parallel: {self.parallel}",
                 f"- end reason: {self.stop_reason or 'queue empty'}",
                 f"- estimated cost: {self.spent:.2f} USD" + (f" (budget {self.args.budget})" if self.args.budget is not None else ""),
                 ""]
        if self.recovered:
            lines += ["## Recovered at start", ""] + [f"- {r}" for r in self.recovered] + [""]
        lines += ["## Cards", ""]
        if not self.results:
            lines.append("No card ran.")
        else:
            lines += ["| Card | Outcome | Commit | Cost | Seconds | Reason |", "|---|---|---|---|---|---|"]
            for r in self.results:
                reason = r["reason"].replace("|", "/").replace("\n", " ")
                lines.append(f"| {r['id']} | {r['outcome']} | {r['sha'] or '-'} | {r['cost']:.2f} | {r['secs']} | {reason} |")
        path = rdir / f"run-{stamp}.md"
        path.write_text("\n".join(lines) + "\n")
        print(f"report: {path}")


def instance_lock(root: Path, conf: dict, dry: bool) -> Path | None:
    """Take the single-instance lock. Returns its path, or None when refused."""
    lock = root / conf["state_dir"] / "run.lock"
    data = read_lock(lock) if lock.exists() else None
    if lock.exists():
        alive = data and data.get("host") == socket.gethostname() and same_process_alive(data)
        if alive and data.get("pid") != os.getpid():
            return None
        if not dry:
            lock.unlink(missing_ok=True)  # dead run: take over
    if dry:
        return lock
    if not create_lock(lock, "run"):
        return None
    return lock


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parallel", type=int, default=0, help="writers at the same time")
    ap.add_argument("--budget", type=float, default=None, help="stop starting cards above this estimated cost (USD)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    ap.add_argument("--lift-stop", action="store_true", help="remove the STOP file, log it, then run")
    ap.add_argument("--resume", action="store_true", help="re-verify and re-review cards in review that have commits")
    ap.add_argument("--config", default=None, help="config file (default: orchestrate.conf in the root)")
    ap.add_argument("--root", default=None, help="repository root (default: the current git toplevel)")
    args = ap.parse_args(argv)

    if args.root:
        root = Path(args.root).resolve()
    else:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if top.returncode != 0:
            print("orchestrate: not inside a git repository", file=sys.stderr)
            return 1
        root = Path(top.stdout.strip())
    conf = load_conf(Path(args.config) if args.config else root / "orchestrate.conf")

    lock = instance_lock(root, conf, args.dry_run)
    if lock is None:
        print("orchestrate: another instance is running (state/run.lock); refusing to start", file=sys.stderr)
        return 2
    try:
        return Orchestrator(root, conf, args).run()
    finally:
        if not args.dry_run:
            lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
