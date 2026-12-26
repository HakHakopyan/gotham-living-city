"""Offline regression tests for the CI-only Gradle timing wrapper."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

WRAPPER = Path(__file__).with_name("gradle_timing_wrapper.sh")


@unittest.skipUnless(shutil.which("bash"), "bash required")
class GradleTimingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.wrapper = self.root / "gradlew"
        shutil.copyfile(WRAPPER, self.wrapper)
        self.wrapper.chmod(0o755)
        self.original = self.root / "gradlew.gotham-original"
        self.original.write_text(
            '#!/usr/bin/env python3\nimport json, os, sys\n'
            'with open(os.environ["FIXTURE_ARGS"], "w") as f: json.dump(sys.argv[1:], f)\n'
            'print("fixture stdout")\nprint("fixture stderr", file=sys.stderr)\n'
            'sys.exit(int(os.environ["FIXTURE_EXIT"]))\n', encoding="utf-8")
        self.original.chmod(0o755)
        self.timings = self.root / "timings.tsv"
        self.args = self.root / "args.json"
        self.env = dict(os.environ, GOTHAM_GRADLE_TIMINGS=str(self.timings),
                        FIXTURE_ARGS=str(self.args), FIXTURE_EXIT="0")

    def invoke(self, *args):
        return subprocess.run([str(self.wrapper), *args], env=self.env,
                              capture_output=True, text=True, timeout=15)

    def test_preserves_arguments_and_streams_without_logging_secrets(self):
        args = ["assembleDebug", "-Pexample=private fixture", "two words", "$(literal)", ""]
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.args.read_text()), args)
        self.assertEqual(result.stdout.strip(), "fixture stdout")
        self.assertEqual(result.stderr.strip(), "fixture stderr")
        self.assertRegex(self.timings.read_text(), r"^\d+\t0\n$")

    def test_failure_status_preserved(self):
        self.env["FIXTURE_EXIT"] = "17"
        result = self.invoke("assembleDebug")
        self.assertEqual(result.returncode, 17)
        self.assertRegex(self.timings.read_text(), r"^\d+\t17\n$")

    def test_two_invocations_append(self):
        self.assertEqual(self.invoke("assembleDebug").returncode, 0)
        self.assertEqual(self.invoke("copyDebug").returncode, 0)
        self.assertEqual(len(self.timings.read_text().splitlines()), 2)

    def test_missing_original_fails(self):
        self.original.unlink()
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertFalse(self.timings.exists())

    def test_unwritable_log_does_not_hide_original_failure(self):
        self.env["GOTHAM_GRADLE_TIMINGS"] = str(self.root / "missing" / "timings.tsv")
        self.assertNotEqual(self.invoke().returncode, 0)
        self.env["FIXTURE_EXIT"] = "17"
        self.assertEqual(self.invoke().returncode, 17)


if __name__ == "__main__":
    unittest.main()
