#!/usr/bin/env python3
"""Eval runner: replays evals/ and writes the comparison table.

Implements docs/measuring.md with the Python standard library only.

  run      for each selected eval and each of k repetitions: temporary git
           worktree at the base commit, fresh writer session with the card,
           graders (shell commands, all exit 0 = pass), one JSON line appended
           to <results_dir>/<label>.jsonl, worktree removed
  compare  reads two labels, prints a markdown table with a verdict per eval
           and overall (keep / reject / inconclusive)

Usage: scripts/evals.py run --label NAME [--only E-01,E-02] [--repeat K] [--dry-run]
       scripts/evals.py compare A B [--out FILE]
Common: [--config FILE] [--root DIR]
Exit codes: 0 ok, 1 usage or eval format error, 3 usage limit hit (run stopped).
It never pushes and never touches the working tree of the repository: sessions
run in temporary detached worktrees.

Machine-readable block of an eval file (in addition to the human text):

    ```eval
    base: <commit or ref>
    timeout_minutes: 15
    max_turns: 30
    budget_usd: 1.50
    repeat: 3
    setup: <shell command run in the worktree before the session>   (repeatable)
    grader: <shell command, run in the worktree, exit 0 = pass>     (repeatable)
    ```

The card text is the content of the section "Card given to the agent". Graders
and setup commands get EVAL_ROOT (the repository), EVAL_WORKTREE and EVAL_ID.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULTS = {
    "evals_dir": "evals",
    "results_dir": "evals/results",
    "writer_cmd": "claude -p --output-format json --permission-mode acceptEdits",
    "default_timeout_minutes": "15",
    "default_repeat": "3",
    "grader_timeout_minutes": "10",
    "worktrees_tmp": "",
    "usage_limit_regex": r"usage limit|rate[ _-]?limit|overloaded|\b429\b|limit will reset",
}

MIN_RUNS = 3  # runs per side needed for a verdict other than inconclusive
NOISE = 0.10  # relative change of cost or duration below which it counts as noise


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


# ---------------------------------------------------------------- parsing

def parse_eval(path: Path) -> dict:
    """Parse one eval file. Problems go to the 'errors' list, never raise."""
    text = path.read_text()
    title = re.search(r"^#\s+(\S+?):", text, re.M)
    ev = {"id": title.group(1) if title else path.stem, "path": path, "errors": [],
          "base": "", "timeout_minutes": None, "max_turns": None, "budget_usd": None,
          "repeat": None, "setup": [], "graders": [], "card": ""}
    section = re.search(r"^##\s+Card given to the agent\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if section:
        lines = [re.sub(r"^\s*>\s?", "", ln) for ln in section.group(1).strip().splitlines()]
        ev["card"] = "\n".join(lines).strip()
    if not ev["card"] or ev["card"].startswith("<Paste"):
        ev["errors"].append("no card text")
    block = re.search(r"^```eval[ \t]*\n(.*?)^```", text, re.M | re.S)
    if not block:
        ev["errors"].append("no ```eval block")
        return ev
    for line in block.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "grader":
            ev["graders"].append(value)
        elif key == "setup":
            ev["setup"].append(value)
        elif key == "base":
            ev["base"] = value
        elif key in ("timeout_minutes", "max_turns", "budget_usd", "repeat"):
            try:
                ev[key] = float(value) if key in ("timeout_minutes", "budget_usd") else int(value)
            except ValueError:
                ev["errors"].append(f"bad number for {key}: {value}")
    if not ev["base"] or "<" in ev["base"]:
        ev["errors"].append("base is not set (placeholder)")
    if not ev["graders"] or any("<" in g and ">" in g for g in ev["graders"]):
        ev["errors"].append("graders missing or still placeholders")
    return ev


def load_evals(evals_dir: Path) -> list[dict]:
    return [parse_eval(p) for p in sorted(evals_dir.glob("E-*.md"))]


# ---------------------------------------------------------------- running

def git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120)


def run_session(cmd: str, prompt: str, cwd: Path, env: dict, timeout_s: float) -> dict:
    """Run one headless session. Returns text, cost, error flag, exit code, timeout flag."""
    try:
        p = subprocess.run(shlex.split(cmd), input=prompt, cwd=cwd, env={**os.environ, **env},
                           capture_output=True, text=True, timeout=timeout_s)
        rc, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        rc, err, timed_out = -1, "timeout", True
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


def run_shell(cmd: str, cwd: Path, env: dict, timeout_s: float) -> int:
    try:
        return subprocess.run(cmd, shell=True, cwd=cwd, env={**os.environ, **env},
                              capture_output=True, text=True, timeout=timeout_s).returncode
    except subprocess.TimeoutExpired:
        return -1


class UsageLimit(Exception):
    pass


def run_once(root: Path, conf: dict, ev: dict, label: str, rep: int) -> dict:
    """One repetition: worktree, session, graders, cleanup. Returns the result record."""
    rec = {"ts": now_iso(), "label": label, "eval": ev["id"], "rep": rep, "base": "",
           "pass": False, "reason": "", "graders": [], "cost": 0.0, "duration_s": 0.0}
    base = git(["rev-parse", "--verify", "--quiet", ev["base"] + "^{commit}"], root)
    if base.returncode != 0:
        rec["reason"] = "base-not-found"
        return rec
    rec["base"] = base.stdout.strip()[:12]
    tmp_parent = conf["worktrees_tmp"] or None
    wt = Path(tempfile.mkdtemp(prefix="eval-", dir=tmp_parent)).resolve() / "wt"
    try:
        add = git(["worktree", "add", "--detach", str(wt), base.stdout.strip()], root)
        if add.returncode != 0:
            rec["reason"] = "worktree-failed"
            return rec
        env = {"EVAL_ROOT": str(root), "EVAL_WORKTREE": str(wt), "EVAL_ID": ev["id"],
               "ORCH_ROLE": "writer", "ORCH_CARD": ev["id"], "ORCH_ROOT": str(wt)}
        gto = float(conf["grader_timeout_minutes"]) * 60
        for cmd in ev["setup"]:
            if run_shell(cmd, wt, env, gto) != 0:
                rec["reason"] = "setup-failed"
                return rec
        cmd = conf["writer_cmd"].replace("{max_turns}", str(ev["max_turns"] or "")).replace(
            "{budget_usd}", str(ev["budget_usd"] or ""))
        timeout_min = ev["timeout_minutes"] or float(conf["default_timeout_minutes"])
        start = time.monotonic()
        sess = run_session(cmd, ev["card"], wt, env, timeout_min * 60)
        rec["duration_s"] = round(time.monotonic() - start, 1)
        rec["cost"] = round(sess["cost"], 4)
        if sess["error"] and re.search(conf["usage_limit_regex"], sess["raw"], re.I):
            raise UsageLimit(ev["id"])
        rec["graders"] = [run_shell(g, wt, env, gto) for g in ev["graders"]]
        graders_ok = all(rc == 0 for rc in rec["graders"])
        if sess["timeout"]:
            rec["reason"] = "timeout"
        elif sess["error"]:
            rec["reason"] = "session-error"
        elif ev["budget_usd"] and rec["cost"] > ev["budget_usd"]:
            rec["reason"] = "over-budget"
        elif not graders_ok:
            rec["reason"] = "grader-failed"
        rec["pass"] = graders_ok and not rec["reason"]
        return rec
    finally:
        git(["worktree", "remove", "--force", str(wt)], root)
        shutil.rmtree(wt.parent, ignore_errors=True)
        git(["worktree", "prune"], root)


def select(evals: list[dict], only: str) -> tuple[list[dict], list[str]]:
    """Returns the evals to run and error messages. Unconfigured evals are skipped
    when running everything, and an error when named with --only."""
    if only:
        wanted = [s.strip() for s in only.split(",") if s.strip()]
        by_id = {e["id"]: e for e in evals}
        errs = [f"{w}: no such eval" for w in wanted if w not in by_id]
        errs += [f"{w}: {'; '.join(by_id[w]['errors'])}" for w in wanted if w in by_id and by_id[w]["errors"]]
        return [by_id[w] for w in wanted if w in by_id and not by_id[w]["errors"]], errs
    return [e for e in evals if not e["errors"]], []


def cmd_run(args, root: Path, conf: dict) -> int:
    evals = load_evals(root / conf["evals_dir"])
    chosen, errs = select(evals, args.only)
    for e in evals:
        if e["errors"] and not args.only:
            print(f"skip {e['id']}: {'; '.join(e['errors'])}", file=sys.stderr)
    for m in errs:
        print(f"evals: {m}", file=sys.stderr)
    if errs or not chosen:
        if not chosen and not errs:
            print("evals: nothing to run", file=sys.stderr)
        return 1
    label = re.sub(r"[^A-Za-z0-9._-]", "-", args.label)
    out_file = root / conf["results_dir"] / f"{label}.jsonl"
    plan = [(e, args.repeat or e["repeat"] or int(conf["default_repeat"])) for e in chosen]
    print(f"label: {label}  results: {out_file.relative_to(root) if out_file.is_relative_to(root) else out_file}")
    for e, k in plan:
        print(f"  {e['id']}: {k} run(s) from {e['base'][:12]}, {len(e['graders'])} grader(s), "
              f"timeout {e['timeout_minutes'] or conf['default_timeout_minutes']} min"
              + (f", budget ${e['budget_usd']}" if e["budget_usd"] else ""))
    if args.dry_run:
        print("dry run: nothing executed, nothing written")
        return 0
    out_file.parent.mkdir(parents=True, exist_ok=True)
    for e, k in plan:
        for rep in range(1, k + 1):
            try:
                rec = run_once(root, conf, e, label, rep)
            except UsageLimit:
                print("usage limit reached: run stopped, nothing recorded for this run", file=sys.stderr)
                return 3
            with out_file.open("a") as f:
                f.write(json.dumps(rec, separators=(",", ":")) + "\n")
            print(f"  {e['id']} #{rep}: {'PASS' if rec['pass'] else 'FAIL'}"
                  f"{' (' + rec['reason'] + ')' if rec['reason'] else ''} "
                  f"${rec['cost']:.2f} {rec['duration_s']}s")
    return 0


# ---------------------------------------------------------------- comparing

def load_results(root: Path, conf: dict, label: str) -> list[dict]:
    path = root / conf["results_dir"] / f"{label}.jsonl"
    if not path.is_file():
        raise SystemExit(f"evals: no results for label '{label}' ({path})")
    return [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]


def sd(values: list[float]) -> float:
    """Sample standard deviation (n - 1); 0 with fewer than two values."""
    n = len(values)
    if n < 2:
        return 0.0
    m = sum(values) / n
    return (sum((v - m) ** 2 for v in values) / (n - 1)) ** 0.5


def stats(runs: list[dict]) -> dict:
    n = len(runs)
    return {"n": n,
            "cost_sd": sd([r["cost"] for r in runs]),
            "dur_sd": sd([r["duration_s"] for r in runs]),
            "rate": sum(1 for r in runs if r["pass"]) / n if n else 0.0,
            "cost": sum(r["cost"] for r in runs) / n if n else 0.0,
            "dur": sum(r["duration_s"] for r in runs) / n if n else 0.0}


def rel(a: float, b: float) -> float:
    """Relative change from a to b; 0 when both are 0."""
    if a == b:
        return 0.0
    return (b - a) / a if a else float("inf")


def verdict(a: dict, b: dict) -> str:
    """keep / reject / inconclusive. See docs/measuring.md.

    inconclusive: fewer than MIN_RUNS runs on either side, or no difference
    beyond noise (success equal, cost and duration within NOISE).
    reject: success drops, or something is worse beyond noise with no gain.
    keep: success does not drop and at least one metric improves
    (success up, or cost or duration down by more than NOISE).
    """
    if a["n"] < MIN_RUNS or b["n"] < MIN_RUNS:
        return "inconclusive"
    if b["rate"] < a["rate"]:
        return "reject"
    changes = [(b["rate"] - a["rate"]), -rel(a["cost"], b["cost"]), -rel(a["dur"], b["dur"])]
    if any(c > (0 if i == 0 else NOISE) for i, c in enumerate(changes)):
        return "keep"
    if any(c < -NOISE for c in changes[1:]):
        return "reject"
    return "inconclusive"


def pct(x: float) -> str:
    return "n/a" if x == float("inf") else f"{x * 100:+.0f}%"


def row(name: str, a: dict, b: dict) -> str:
    return (f"| {name} | {a['n']}/{b['n']} | {a['rate'] * 100:.0f}% | {b['rate'] * 100:.0f}% "
            f"| {(b['rate'] - a['rate']) * 100:+.0f} pts | ${a['cost']:.2f} ±{a['cost_sd']:.2f} | ${b['cost']:.2f} ±{b['cost_sd']:.2f} "
            f"| {pct(rel(a['cost'], b['cost']))} | {a['dur']:.0f}s ±{a['dur_sd']:.0f} | {b['dur']:.0f}s ±{b['dur_sd']:.0f} "
            f"| {pct(rel(a['dur'], b['dur']))} | {verdict(a, b)} |")


def build_table(la: str, lb: str, ra: list[dict], rb: list[dict]) -> str:
    ids = sorted({r["eval"] for r in ra} | {r["eval"] for r in rb})
    out = [f"# Eval comparison: {la} vs {lb}", "",
           f"A = `{la}` (baseline), B = `{lb}`. Success is the share of runs where all graders pass "
           "(first-pass success, pass@1).", "",
           "| Eval | Runs A/B | Success A | Success B | Delta | Cost A | Cost B | Delta | Time A | Time B | Delta | Verdict |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in ids:
        out.append(row(i, stats([r for r in ra if r["eval"] == i]), stats([r for r in rb if r["eval"] == i])))
    out.append(row("**Overall**", stats(ra), stats(rb)))
    out += ["", "Rule: keep only if success does not drop and at least one metric improves "
            f"(success up, or mean cost or time down by more than {NOISE * 100:.0f}%). "
            f"Inconclusive with fewer than {MIN_RUNS} runs on either side, or when nothing moves beyond "
            "noise. Reject when success drops, or something gets worse with no gain.",
            "", "Cost and time are the mean ± the sample standard deviation across runs. "
            "Three runs are a starting threshold, not statistical proof: when the spread is as large as "
            "the delta, run more repeats."]
    return "\n".join(out) + "\n"


def cmd_compare(args, root: Path, conf: dict) -> int:
    table = build_table(args.a, args.b, load_results(root, conf, args.a), load_results(root, conf, args.b))
    print(table, end="")
    if args.out:
        out = Path(args.out)
        out = out if out.is_absolute() else root / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(table)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=None, help="config file (default: evals.conf in the root)")
    ap.add_argument("--root", default=None, help="repository root (default: the current git toplevel)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run evals and append results")
    r.add_argument("--label", required=True, help="variant name, e.g. baseline or new-rule")
    r.add_argument("--only", default="", help="comma-separated eval ids (default: all)")
    r.add_argument("--repeat", type=int, default=0, help="repetitions per eval (default: the eval's, else the config's)")
    r.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    c = sub.add_parser("compare", help="compare two labels")
    c.add_argument("a", help="baseline label")
    c.add_argument("b", help="candidate label")
    c.add_argument("--out", default=None, help="also write the table to this file (e.g. evals/results/compare-A-vs-B.md)")
    args = ap.parse_args(argv)

    if args.root:
        root = Path(args.root).resolve()
    else:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if top.returncode != 0:
            print("evals: not inside a git repository", file=sys.stderr)
            return 1
        root = Path(top.stdout.strip())
    conf = load_conf(Path(args.config) if args.config else root / "evals.conf")
    return cmd_run(args, root, conf) if args.cmd == "run" else cmd_compare(args, root, conf)


if __name__ == "__main__":
    sys.exit(main())
