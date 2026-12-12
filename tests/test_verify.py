"""Tests for the profile lines of scripts/verify.sh (optional per-card checks)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class TestProfiles(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        (self.tmp / "scripts").mkdir()
        shutil.copy(REPO / "scripts" / "verify.sh", self.tmp / "scripts" / "verify.sh")
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.tmp, check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def verify(self, conf, *args, profiles=None):
        (self.tmp / "scripts" / "verify.conf").write_text(conf)
        env = {k: v for k, v in os.environ.items() if k != "PROFILES"}
        if profiles is not None:
            env["PROFILES"] = profiles
        return subprocess.run(["bash", "scripts/verify.sh", *args], cwd=self.tmp, env=env,
                              capture_output=True, text=True, timeout=60)

    CONF = "base | true\n[saas] migrations | echo ran-saas >&2; false\n[security] audit | true\n"

    def test_core_check_always_runs_profile_check_skipped_by_default(self):
        r = self.verify(self.CONF)
        self.assertIn("VERIFY: PASS", r.stdout, r.stdout)
        self.assertIn("skip  migrations (profile saas not enabled)", r.stdout)

    def test_flag_enables_a_profile_check_and_its_failure_counts(self):
        r = self.verify(self.CONF, "--profiles", "saas")
        self.assertIn("VERIFY: FAIL at migrations", r.stdout, r.stdout)

    def test_env_and_conf_line_enable_profiles(self):
        r = self.verify(self.CONF, profiles="security")
        self.assertIn("ok    audit", r.stdout)
        self.assertIn("VERIFY: PASS", r.stdout)
        r = self.verify("PROFILES=saas\n" + self.CONF)
        self.assertIn("VERIFY: FAIL at migrations", r.stdout, r.stdout)

    def test_flag_overrides_conf_line(self):
        r = self.verify("PROFILES=saas\n" + self.CONF, "--profiles", "none")
        self.assertIn("VERIFY: PASS", r.stdout, r.stdout)


if __name__ == "__main__":
    unittest.main()
