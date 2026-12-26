"""Synthetic validator tests; the real Character Studio report is separate."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_report import validate_report, ReportError


def valid_report():
    pickup = {
        "before": {"attached": False, "prop_position_m": [0, 0, 0]},
        "contact": {"attached": True, "reachable": True, "hand_to_target_m": 0.01, "clearance_m": 0},
        "lift": {"prop_position_m": [0, 0.2, 0]},
        "depart": {"attached": True}, "repeat_equal": True,
    }
    checks = {name: copy.deepcopy(pickup) for name in ("envelope", "parcel", "cup")}
    checks.update({
        "table": [{"clearance_m": 0}],
        "floor": [{"attached": False, "prop_position_m": [0, 0, 0]}, {"attached": True, "prop_position_m": [0, 0.2, 0]}],
        "crouch": [{"hip_y_m": 1}, {"hip_y_m": 0.7}],
        "jump": [{"foot_y_m": 0}, {"foot_y_m": 0.4}],
        "sit": [{"hip_y_m": 0.5}, {"hip_y_m": 1}],
        "walk": [{"hand_position_m": [0, 0, 0]}, {"hand_position_m": [0.1, 0, 0]}],
        "fit_variants": {"0.86_m": {"attached": True}, "pause": {"stage": "pause", "attached": False},
                         "out_of_reach": {"attached": False, "reachable": False}},
    })
    return {"schema": 1, "checks": checks}


class ReportTests(unittest.TestCase):
    def test_valid(self):
        validate_report(valid_report())

    def test_reject_contact_and_missing_stow(self):
        report = valid_report()
        with self.assertRaises(ReportError):
            validate_report(report, require_stow=True)
        report["checks"]["cup"]["contact"]["hand_to_target_m"] = 0.04
        with self.assertRaises(ReportError):
            validate_report(report)

    def test_cli_with_and_without_optimization(self):
        script = Path(__file__).with_name("check_report.py")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            for flags in ([], ["-O"]):
                for report, valid in ((valid_report(), True), ({"schema": 1, "checks": {}}, False),
                                      ({"schema": 2, "checks": valid_report()["checks"]}, False)):
                    with self.subTest(flags=flags, valid=valid, schema=report["schema"]):
                        path.write_text(json.dumps(report), encoding="utf-8")
                        result = subprocess.run([sys.executable, *flags, str(script), str(path)],
                                                capture_output=True, text=True)
                        self.assertEqual(result.returncode == 0, valid, result.stderr)
                        self.assertEqual("CHARACTER_STUDIO_CHECKS_PASS" in result.stdout, valid)
