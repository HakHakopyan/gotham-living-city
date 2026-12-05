"""Run Weather Studio contract tests with no city, lab scene or product assets."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from verify_components import ROOT

# Roundtrip consumes a separately generated sample GLB and stays in the
# existing Blender/Godot integration check, never skipped by this probe.
ROUNDTRIP = "test_surface_roundtrip.gd"
REQUIRED = {"test_weather.gd": "Weather reference tests PASS",
            "test_component_sdk.gd": "SDK contract tests PASS",
            "test_weather_surface.gd": "Weather surface tests PASS",
            "test_surface_memory.gd": "Weather surface memory tests PASS",
            "test_contact_grid.gd": "Weather contact grid tests PASS",
            "test_cinematic_snow.gd": "Cinematic snow budget tests PASS",
            "test_city_weather.gd": "City weather contract PASS"}
TOOLS = {"asset_surface_handoff.py", "surface_aggregation.py"}


def select(path):
    if path.startswith(("addons/", "contracts/")):
        return True
    p = Path(path)
    if p.parent.as_posix() == "tests":
        return p.name.startswith("test_") and p.suffix in {".gd", ".py"} and p.name != ROUNDTRIP
    return p.parent.as_posix() == "tools" and p.name in TOOLS


def run(args, cwd, log):
    completed = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, timeout=120)
    log.write_text(completed.stdout, encoding="utf-8")
    print(completed.stdout, end="", flush=True)
    if completed.returncode or re.search(r"SCRIPT ERROR|Parse Error|ERROR:", completed.stdout):
        raise ValueError("isolated weather command failed: " + str(args))
    return completed.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {"schema": 1, "scope": "weather_content_free_contracts", "status": "FAIL",
              "release_authorized": False, "tests": []}
    try:
        binary = shutil.which(args.godot)
        if not binary:
            raise ValueError("Godot executable missing")
        with tempfile.TemporaryDirectory(prefix="weather-content-free-") as tmp:
            root = Path(tmp)
            tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "weather-studio"], cwd=ROOT).decode().split("\0")
            files = {}
            for rel in sorted(set(tracked) - {""}):
                path = rel.removeprefix("weather-studio/")
                if not select(path):
                    continue
                source = ROOT / rel
                if source.is_symlink() or not source.resolve().is_relative_to(ROOT.resolve()):
                    raise ValueError("unsafe weather input " + rel)
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                files[path] = hashlib.sha256(target.read_bytes()).hexdigest()
            report["copied_files"] = files
            tests = sorted((root / "tests").glob("test_*.gd"))
            if not set(REQUIRED).issubset({p.name for p in tests}) or not (root / "addons").is_dir():
                raise ValueError("missing weather contract tests")
            absent = ["lab", "city", "assets", "world-definition", "sdk", "docs"]
            if any((root / p).exists() for p in absent):
                raise ValueError("unexpected content in weather workspace")
            report["absent_product_inputs"] = absent
            (root / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="Portable Contract Fixture"\n'
                '[rendering]\nrenderer/rendering_method="gl_compatibility"\n', encoding="utf-8")
            run([binary, "--headless", "--path", str(root), "--editor", "--import", "--quit"],
                root, output / "import.log")
            for test in tests:
                out = run([binary, "--headless", "--path", str(root), "--script",
                           "res://tests/" + test.name], root, output / (test.stem + ".log"))
                if REQUIRED.get(test.name, "PASS") not in out:
                    raise ValueError("missing success marker: " + test.name)
                report["tests"].append(test.name)
            run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
                root, output / "python-tests.log")
            report["python_tests"] = sorted(p.name for p in (root / "tests").glob("test_*.py"))
            if not report["python_tests"]:
                raise ValueError("missing portable Python tests")
            report["status"] = "PASS"
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "copied_files"}, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
