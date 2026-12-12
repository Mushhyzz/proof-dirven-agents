"""Tests for scripts/orchestrate.py, using a fake agent command and a temp git repo."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCRIPT = REPO / "scripts" / "orchestrate.py"
FAKE = HERE / "fixtures" / "fake_claude.py"
sys.path.insert(0, str(REPO / "scripts"))
import orchestrate  # noqa: E402

CARD = """# {id}: card {id}

| Field | Value |
|---|---|
| Priority | {prio} <!-- note --> |
| Depends on | {deps} |
| Status | {status} |
| Created | {created} |

## Scope

```
{scope}
```

## Acceptance criteria

{body}
"""


def sh(*args, cwd, check=True):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=check)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        sh("git", "init", "-q", "-b", "main", cwd=self.root)
        (self.root / "scripts").mkdir()
        shutil.copy(REPO / "scripts" / "verify.sh", self.root / "scripts" / "verify.sh")
        (self.root / "scripts" / "verify.conf").write_text("")
        (self.root / ".gitignore").write_text(".claude/scope.txt\n.orchestrator/\n.worktrees/\nSTOP\n.fake-events\n")
        (self.root / "cards").mkdir()
        (self.root / "README.md").write_text("x\n")
        self.conf = self.root / "orchestrate.conf"
        self.write_conf()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_conf(self, **extra):
        values = {"writer_cmd": f"{sys.executable} {FAKE}", "reviewer_cmd": f"{sys.executable} {FAKE}"}
        values.update(extra)
        self.conf.write_text("".join(f"{k}={v}\n" for k, v in values.items()))

    def card(self, cid, prio="P2", deps="none", status="todo", scope=None, body="", created="2026-01-01"):
        scope = scope if scope is not None else f"src/{cid}.txt"
        (self.root / "cards" / f"{cid}.md").write_text(
            CARD.format(id=cid, prio=prio, deps=deps, status=status, scope=scope, body=body, created=created))

    def commit_all(self):
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-q", "-m", "init", cwd=self.root)

    def run_orch(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(self.conf), *args],
                              capture_output=True, text=True, timeout=120)

    def status(self, cid):
        return orchestrate.parse_card(self.root / "cards" / f"{cid}.md")["status"]

    def text(self, cid):
        return (self.root / "cards" / f"{cid}.md").read_text()

    def events(self):
        p = self.root / ".fake-events"
        rows = [l.split() for l in p.read_text().splitlines()] if p.exists() else []
        return [(float(t), c, r, k) for t, c, r, k in rows]

    def started_order(self):
        return [c for _, c, r, k in self.events() if r == "writer" and k == "start"]

    def dead_pid(self):
        p = subprocess.Popen([sys.executable, "-c", "pass"])
        p.wait()
        return p.pid


class TestQueue(Base):
    def test_priority_then_oldest(self):
        self.card("low", prio="P3", created="2026-01-01")
        self.card("new", prio="P1", created="2026-03-01")
        self.card("old", prio="P1", created="2026-02-01")
        self.card("top", prio="P0", created="2026-04-01")
        self.commit_all()
        r = self.run_orch()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(self.started_order(), ["top", "old", "new", "low"])

    def test_dependency_waits(self):
        self.card("a", prio="P3")
        self.card("b", prio="P0", deps="a")
        self.card("c", prio="P0", deps="missing")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.started_order(), ["a", "b"])
        self.assertEqual(self.status("c"), "todo")


class TestDoneRequiresProof(Base):
    def test_all_proofs_gives_done(self):
        self.card("a", body="FAKE-WRITER: commit")
        self.commit_all()
        r = self.run_orch()
        self.assertEqual(self.status("a"), "done", r.stdout)
        self.assertIn("VERDICT: PASS", self.text("a"))
        report = list((self.root / ".orchestrator" / "reports").glob("run-*.md"))
        self.assertEqual(len(report), 1)
        self.assertIn("| a | done |", report[0].read_text())

    def test_no_commit_is_not_done(self):
        self.card("a", body="FAKE-WRITER: nocommit")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.status("a"), "todo")
        self.assertIn("no commits", self.text("a"))
        self.assertNotIn("reviewer", {r for _, _, r, _ in self.events()})

    def test_verify_fail_is_not_done(self):
        self.card("a", body="FAKE-WRITER: outside")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.status("a"), "todo")
        self.assertIn("VERIFY: PASS", self.text("a"))  # the reason mentions the missing line
        self.assertNotIn("reviewer", {r for _, _, r, _ in self.events()})

    def test_reviewer_changes_is_not_done(self):
        self.card("a", body="FAKE-REVIEW: CHANGES")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.status("a"), "todo")
        self.assertIn("CHANGES", self.text("a"))

    def test_reviewer_without_verdict_goes_to_review(self):
        self.card("a", body="FAKE-REVIEW: NONE")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.status("a"), "review")

    def test_redo_limit_needs_human(self):
        self.write_conf(max_attempts="2")
        self.card("a", body="FAKE-REVIEW: CHANGES")
        self.commit_all()
        self.run_orch()
        self.run_orch()
        self.assertEqual(self.status("a"), "needs-human")


class TestLocksAndScopes(Base):
    def test_existing_lock_blocks_card(self):
        self.card("a")
        self.commit_all()
        lock = self.root / ".orchestrator" / "locks"
        lock.mkdir(parents=True)
        orchestrate.create_lock(lock / "a.lock", "a")
        r = self.run_orch()
        self.assertEqual(self.started_order(), [], r.stdout)
        self.assertEqual(self.status("a"), "todo")

    def test_create_lock_is_exclusive(self):
        p = self.tmp / "x.lock"
        self.assertTrue(orchestrate.create_lock(p, "x"))
        self.assertFalse(orchestrate.create_lock(p, "x"))

    def test_overlapping_scopes_never_run_together(self):
        self.write_conf(parallel="2", writer_cmd=f"{sys.executable} {FAKE}")
        self.card("a", scope="src/shared/", body="FAKE-FILE: src/shared/a.txt\nFAKE-SLEEP: 0.6")
        self.card("b", scope="src/shared/sub/", body="FAKE-FILE: src/shared/sub/b.txt\nFAKE-SLEEP: 0.6")
        self.commit_all()
        self.run_orch("--parallel", "2")
        ev = {(c, k): t for t, c, r, k in self.events() if r == "writer"}
        first, second = sorted(["a", "b"], key=lambda c: ev[(c, "start")])
        self.assertGreaterEqual(ev[(second, "start")], ev[(first, "end")])
        self.assertEqual((self.status("a"), self.status("b")), ("done", "done"))

    def test_disjoint_scopes_run_in_parallel_in_worktrees(self):
        self.card("a", body="FAKE-SLEEP: 0.8")
        self.card("b", body="FAKE-SLEEP: 0.8")
        self.commit_all()
        self.run_orch("--parallel", "2")
        ev = {(c, k): t for t, c, r, k in self.events() if r == "writer"}
        self.assertLess(max(ev[("a", "start")], ev[("b", "start")]), min(ev[("a", "end")], ev[("b", "end")]))
        self.assertTrue((self.root / ".worktrees" / "a" / "src" / "a.txt").exists())
        self.assertTrue((self.root / ".worktrees" / "b" / "src" / "b.txt").exists())
        self.assertFalse((self.root / "src").exists())

    def test_scope_overlap_function(self):
        o = orchestrate.scopes_overlap
        self.assertTrue(o(["src/"], ["src/a/"]))
        self.assertTrue(o(["src/*.py"], ["src/x.py"]))
        self.assertFalse(o(["src/a/"], ["src/b/"]))
        self.assertTrue(o([], ["src/b/"]))


class TestStopAndLimits(Base):
    def test_stop_during_run_starts_nothing_new(self):
        self.card("a", prio="P0", body="FAKE-STOP: yes")
        self.card("b", prio="P1")
        self.commit_all()
        self.run_orch()
        self.assertEqual(self.started_order(), ["a"])
        self.assertEqual(self.status("a"), "done")  # the running card finished
        self.assertEqual(self.status("b"), "todo")
        self.assertTrue((self.root / "STOP").exists())  # never removed silently

    def test_stop_present_at_start(self):
        self.card("a")
        self.commit_all()
        (self.root / "STOP").write_text("")
        r = self.run_orch()
        self.assertEqual(r.returncode, 4)
        self.assertEqual(self.started_order(), [])
        self.assertTrue((self.root / "STOP").exists())

    def test_lift_stop_is_explicit_and_logged(self):
        self.card("a")
        self.commit_all()
        (self.root / "STOP").write_text("")
        r = self.run_orch("--lift-stop")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.root / "STOP").exists())
        self.assertIn("STOP lifted", (self.root / ".orchestrator" / "orchestrate.log").read_text())
        self.assertEqual(self.status("a"), "done")

    def test_usage_limit_ends_cleanly_without_failing_card(self):
        self.card("a", prio="P0", body="FAKE-WRITER: limit")
        self.card("b", prio="P1")
        self.commit_all()
        r = self.run_orch()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.started_order(), ["a"])
        self.assertEqual(self.status("a"), "todo")
        self.assertNotIn("orchestrator: redo", self.text("a"))
        self.assertEqual(self.status("b"), "todo")
        report = next((self.root / ".orchestrator" / "reports").glob("run-*.md")).read_text()
        self.assertIn("usage limit", report)

    def test_budget_stops_new_cards(self):
        self.card("a", prio="P0")
        self.card("b", prio="P1")
        self.commit_all()
        self.run_orch("--budget", "0.3")  # one card costs 0.50 (writer + reviewer)
        self.assertEqual(self.started_order(), ["a"])
        self.assertEqual(self.status("b"), "todo")

    def test_budget_ignored_when_no_cost(self):
        self.card("a")
        self.commit_all()
        r = self.run_orch("--budget", "100")
        self.assertEqual(self.status("a"), "done", r.stdout)


class TestRecoveryAndInstance(Base):
    def make_lock(self, cid, pid, started=None):
        d = self.root / ".orchestrator" / "locks"
        d.mkdir(parents=True, exist_ok=True)
        import json
        import socket
        (d / f"{cid}.lock").write_text(json.dumps(
            {"card": cid, "pid": pid, "host": socket.gethostname(), "started": started or time.time()}))

    def test_dead_lock_and_in_progress_card_go_back_to_queue(self):
        self.card("a", status="in-progress")
        self.commit_all()
        self.make_lock("a", self.dead_pid())
        r = self.run_orch()
        self.assertEqual(self.status("a"), "done", r.stdout)
        self.assertIn("recovered", self.text("a"))
        self.assertFalse((self.root / ".orchestrator" / "locks" / "a.lock").exists())

    def test_old_lock_is_stale_even_if_pid_lives(self):
        self.card("a", status="in-progress")
        self.commit_all()
        self.make_lock("a", os.getpid(), started=time.time() - 100 * 3600)
        self.run_orch()
        self.assertEqual(self.status("a"), "done")

    def test_recovery_keeps_commits_and_saves_patch(self):
        self.card("a", status="in-progress")
        self.commit_all()
        wt = self.root / ".worktrees" / "a"
        sh("git", "worktree", "add", str(wt), "-b", "card/a", "main", cwd=self.root)
        (wt / "f.txt").write_text("committed\n")
        sh("git", "add", "f.txt", cwd=wt)
        sh("git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-q", "-m", "w", cwd=wt)
        (wt / "f.txt").write_text("uncommitted edit\n")
        self.make_lock("a", self.dead_pid())
        self.run_orch()
        self.assertEqual(self.status("a"), "review")
        self.assertEqual((wt / "f.txt").read_text(), "uncommitted edit\n")  # nothing reset
        self.assertIn("uncommitted edit", (self.root / "cards" / "a.recovered.patch").read_text())
        self.assertEqual(self.started_order(), [])  # not restarted behind anyone's back

    def test_single_instance(self):
        self.card("a")
        self.commit_all()
        d = self.root / ".orchestrator"
        d.mkdir()
        import json
        import socket
        (d / "run.lock").write_text(json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "started": time.time()}))
        r = self.run_orch()
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.started_order(), [])
        self.assertEqual(self.run_orch("--dry-run").returncode, 2)
        self.assertEqual(self.status("a"), "todo")

    def test_dead_instance_lock_is_taken_over(self):
        self.card("a")
        self.commit_all()
        d = self.root / ".orchestrator"
        d.mkdir()
        import json
        import socket
        (d / "run.lock").write_text(json.dumps({"pid": self.dead_pid(), "host": socket.gethostname(), "started": time.time()}))
        self.assertEqual(self.run_orch().returncode, 0)
        self.assertEqual(self.status("a"), "done")
        self.assertFalse((d / "run.lock").exists())


class TestDryRun(Base):
    def test_dry_run_writes_nothing(self):
        self.card("a", prio="P0")
        self.card("b", prio="P1", deps="a")
        self.commit_all()
        before = sh("git", "status", "--porcelain", "--ignored", cwd=self.root).stdout
        r = self.run_orch("--dry-run", "--parallel", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("a (P0)", r.stdout)
        self.assertIn("waiting for a", r.stdout)
        after = sh("git", "status", "--porcelain", "--ignored", cwd=self.root).stdout
        self.assertEqual(before, after)
        self.assertFalse((self.root / ".orchestrator").exists())
        self.assertFalse((self.root / ".worktrees").exists())
        self.assertEqual(self.status("a"), "todo")
        self.assertEqual(self.started_order(), [])


if __name__ == "__main__":
    unittest.main()
