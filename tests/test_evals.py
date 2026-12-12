"""Tests for scripts/evals.py, using the fake agent command and a temp git repo."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCRIPT = REPO / "scripts" / "evals.py"
FAKE = HERE / "fixtures" / "fake_claude.py"
sys.path.insert(0, str(REPO / "scripts"))
import evals  # noqa: E402

EVAL = """# {id}: eval {id}

| Field | Value |
|---|---|
| Kind | capability |

## Card given to the agent

> **Title:** do the thing
> {directive}

## Run block

```eval
base: {base}
timeout_minutes: {timeout}
{extra}
{graders}
```
"""


def sh(*args, cwd, check=True):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=check)


def rec(ev, ok, cost=0.25, dur=10.0):
    return {"eval": ev, "pass": ok, "cost": cost, "duration_s": dur}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.root = self.tmp / "repo"
        (self.root / "evals").mkdir(parents=True)
        sh("git", "init", "-q", "-b", "main", cwd=self.root)
        (self.root / "README.md").write_text("x\n")
        (self.root / ".gitignore").write_text(".fake-events\n")
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-q", "-m", "init", cwd=self.root)
        self.sha = sh("git", "rev-parse", "HEAD", cwd=self.root).stdout.strip()
        self.conf = self.root / "evals.conf"
        self.write_conf()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_conf(self, **extra):
        values = {"writer_cmd": f"{sys.executable} {FAKE}", "worktrees_tmp": str(self.tmp)}
        values.update(extra)
        self.conf.write_text("".join(f"{k}={v}\n" for k, v in values.items()))

    def eval(self, eid, directive="FAKE-WRITER: commit", base=None, timeout="1", extra="", graders=None):
        graders = graders if graders is not None else [f"grader: test -f src/{eid}.txt"]
        (self.root / "evals" / f"{eid}.md").write_text(EVAL.format(
            id=eid, directive=directive, base=base or self.sha, timeout=timeout, extra=extra,
            graders="\n".join(graders)))

    def run_evals(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--config", str(self.conf), *args],
                              capture_output=True, text=True, timeout=120)

    def results(self, label):
        path = self.root / "evals" / "results" / f"{label}.jsonl"
        return [json.loads(ln) for ln in path.read_text().splitlines()]

    def worktrees(self):
        return sh("git", "worktree", "list", "--porcelain", cwd=self.root).stdout.count("worktree ")


class Parsing(Base):
    def test_parse_block(self):
        self.eval("E-01", extra="max_turns: 30\nbudget_usd: 1.5\nrepeat: 2\nsetup: echo hi",
                  graders=["grader: true", "grader: test -f x"])
        ev = evals.parse_eval(self.root / "evals" / "E-01.md")
        self.assertEqual(ev["errors"], [])
        self.assertEqual((ev["id"], ev["base"], ev["max_turns"], ev["budget_usd"], ev["repeat"]),
                         ("E-01", self.sha, 30, 1.5, 2))
        self.assertEqual(ev["graders"], ["true", "test -f x"])
        self.assertEqual(ev["setup"], ["echo hi"])
        self.assertIn("FAKE-WRITER: commit", ev["card"])
        self.assertNotIn(">", ev["card"])

    def test_shipped_example_is_unconfigured(self):
        ev = evals.parse_eval(REPO / "evals" / "E-01-example.md")
        self.assertTrue(ev["errors"])
        self.assertEqual(ev["id"], "E-01")
        self.assertTrue(ev["graders"])

    def test_template_has_block(self):
        self.assertIn("```eval", (REPO / "templates" / "eval.md").read_text())

    def test_missing_block(self):
        (self.root / "evals" / "E-09.md").write_text("# E-09: x\n\n## Card given to the agent\n\nhello\n")
        ev = evals.parse_eval(self.root / "evals" / "E-09.md")
        self.assertTrue(any("eval" in e for e in ev["errors"]))


class Running(Base):
    def test_pass_fail_by_graders(self):
        self.eval("E-01")
        self.eval("E-02", graders=["grader: test -f nope.txt"])
        r = self.run_evals("run", "--label", "base", "--repeat", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        by = {x["eval"]: x for x in self.results("base")}
        self.assertTrue(by["E-01"]["pass"])
        self.assertFalse(by["E-02"]["pass"])
        self.assertEqual(by["E-02"]["reason"], "grader-failed")
        self.assertEqual(by["E-01"]["cost"], 0.25)
        self.assertEqual(by["E-01"]["graders"], [0])

    def test_all_graders_must_pass(self):
        self.eval("E-01", graders=["grader: test -f src/E-01.txt", "grader: false"])
        self.run_evals("run", "--label", "base", "--repeat", "1")
        self.assertFalse(self.results("base")[0]["pass"])

    def test_repeat_and_only(self):
        self.eval("E-01")
        self.eval("E-02")
        self.run_evals("run", "--label", "v", "--only", "E-02", "--repeat", "3")
        rows = self.results("v")
        self.assertEqual([(x["eval"], x["rep"]) for x in rows], [("E-02", 1), ("E-02", 2), ("E-02", 3)])
        self.run_evals("run", "--label", "v", "--only", "E-02", "--repeat", "1")
        self.assertEqual(len(self.results("v")), 4)  # appended

    def test_repeat_from_block(self):
        self.eval("E-01", extra="repeat: 2")
        self.run_evals("run", "--label", "v")
        self.assertEqual(len(self.results("v")), 2)

    def test_timeout(self):
        self.eval("E-01", directive="FAKE-SLEEP: 5", timeout="0.01")
        self.run_evals("run", "--label", "v", "--repeat", "1")
        row = self.results("v")[0]
        self.assertFalse(row["pass"])
        self.assertEqual(row["reason"], "timeout")
        self.assertEqual(self.worktrees(), 1)

    def test_budget(self):
        self.eval("E-01", extra="budget_usd: 0.10")
        self.run_evals("run", "--label", "v", "--repeat", "1")
        row = self.results("v")[0]
        self.assertFalse(row["pass"])
        self.assertEqual(row["reason"], "over-budget")

    def test_session_error(self):
        self.eval("E-01", directive="FAKE-WRITER: nocommit")  # exits 0, nothing created
        self.run_evals("run", "--label", "v", "--repeat", "1")
        self.assertFalse(self.results("v")[0]["pass"])

    def test_usage_limit_stops_without_record(self):
        self.eval("E-01", directive="FAKE-WRITER: limit")
        r = self.run_evals("run", "--label", "v", "--repeat", "2")
        self.assertEqual(r.returncode, 3)
        self.assertFalse((self.root / "evals" / "results" / "v.jsonl").exists())
        self.assertEqual(self.worktrees(), 1)

    def test_worktree_cleaned_and_main_untouched(self):
        self.eval("E-01")
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "commit", "-q", "-m", "evals", cwd=self.root)
        before = sh("git", "status", "--porcelain", cwd=self.root).stdout
        head = sh("git", "rev-parse", "HEAD", cwd=self.root).stdout
        self.run_evals("run", "--label", "v", "--repeat", "2")
        self.assertEqual(self.worktrees(), 1)
        self.assertEqual(list(self.tmp.glob("eval-*")), [])
        self.assertFalse((self.root / "src").exists())
        self.assertEqual(sh("git", "rev-parse", "HEAD", cwd=self.root).stdout, head)
        after = sh("git", "status", "--porcelain", cwd=self.root).stdout
        self.assertEqual(after.replace("?? evals/results/\n", ""), before)

    def test_setup_and_env(self):
        self.eval("E-01", extra="setup: touch prepared.txt",
                  graders=["grader: test -f prepared.txt", 'grader: test "$EVAL_ID" = E-01',
                           'grader: test -f "$EVAL_ROOT/README.md"'])
        self.run_evals("run", "--label", "v", "--repeat", "1")
        self.assertTrue(self.results("v")[0]["pass"])

    def test_base_not_found(self):
        self.eval("E-01", base="deadbeef" * 5)
        self.run_evals("run", "--label", "v", "--repeat", "1")
        self.assertEqual(self.results("v")[0]["reason"], "base-not-found")

    def test_unconfigured_skipped_or_refused(self):
        self.eval("E-01")
        self.eval("E-02", base="<sha>")
        r = self.run_evals("run", "--label", "v", "--repeat", "1")
        self.assertEqual(r.returncode, 0)
        self.assertEqual([x["eval"] for x in self.results("v")], ["E-01"])
        self.assertIn("skip E-02", r.stderr)
        r = self.run_evals("run", "--label", "w", "--only", "E-02")
        self.assertEqual(r.returncode, 1)

    def test_dry_run_writes_nothing(self):
        self.eval("E-01")
        r = self.run_evals("run", "--label", "v", "--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertIn("E-01: 3 run(s)", r.stdout)
        self.assertFalse((self.root / "evals" / "results").exists())
        self.assertEqual(self.worktrees(), 1)
        self.assertFalse((self.root / ".fake-events").exists())
        self.assertEqual(list(self.tmp.glob("eval-*")), [])


class Comparing(Base):
    def stats(self, rows):
        return evals.stats(rows)

    def v(self, a, b):
        return evals.verdict(self.stats(a), self.stats(b))

    def test_verdicts(self):
        a = [rec("E", True), rec("E", False), rec("E", True)]
        self.assertEqual(self.v(a, [rec("E", True), rec("E", True), rec("E", True)]), "keep")
        self.assertEqual(self.v(a, [rec("E", True), rec("E", False), rec("E", False)]), "reject")
        cheaper = [rec("E", True, cost=0.10), rec("E", False, cost=0.10), rec("E", True, cost=0.10)]
        self.assertEqual(self.v(a, cheaper), "keep")
        noisy = [rec("E", True, cost=0.26), rec("E", False), rec("E", True, dur=10.5)]
        self.assertEqual(self.v(a, noisy), "inconclusive")
        pricier = [rec("E", True, cost=0.50), rec("E", False, cost=0.50), rec("E", True, cost=0.50)]
        self.assertEqual(self.v(a, pricier), "reject")

    def test_stats_standard_deviation(self):
        st = self.stats([rec("E", True, cost=0.10, dur=10), rec("E", True, cost=0.20, dur=20), rec("E", True, cost=0.30, dur=30)])
        self.assertAlmostEqual(st["cost_sd"], 0.10)  # sample sd (n - 1)
        self.assertAlmostEqual(st["dur_sd"], 10.0)
        self.assertEqual(self.stats([rec("E", True)])["cost_sd"], 0.0)  # one run: no spread

    def test_compare_table_shows_spread(self):
        a = [rec("E", True, cost=0.10), rec("E", True, cost=0.30), rec("E", True, cost=0.20)]
        table = evals.build_table("A", "B", a, a)
        self.assertIn("$0.20 ±0.10", table)
        self.assertIn("standard deviation", table)

    def test_inconclusive_few_runs(self):
        self.assertEqual(self.v([rec("E", True)] * 2, [rec("E", True, cost=0.01)] * 3), "inconclusive")
        self.assertEqual(self.v([rec("E", True)] * 3, [rec("E", False)] * 2), "inconclusive")

    def test_compare_table_and_out(self):
        self.eval("E-01")
        self.run_evals("run", "--label", "A", "--repeat", "3")
        self.write_conf(writer_cmd=f"{sys.executable} {FAKE}")
        self.run_evals("run", "--label", "B", "--repeat", "3")
        r = self.run_evals("compare", "A", "B", "--out", "evals/results/compare-A-vs-B.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| E-01 | 3/3 | 100% | 100% |", r.stdout)
        self.assertIn("| **Overall** |", r.stdout)
        self.assertIn("inconclusive", r.stdout)
        self.assertEqual((self.root / "evals" / "results" / "compare-A-vs-B.md").read_text(), r.stdout)

    def test_compare_missing_label(self):
        r = self.run_evals("compare", "nope", "nada")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no results", r.stderr)


if __name__ == "__main__":
    unittest.main()
