"""Check GLBs, replay a scene and index the matching evidence."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SCENARIOS = ("reference", "idle", "blocked")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def changed_inputs(previous, current):
    return [
        {"input": key, "before": previous.get(key), "after": current.get(key)}
        for key in sorted(previous.keys() | current.keys())
        if previous.get(key) != current.get(key)
    ]


def run_command(command, log):
    completed = subprocess.run(command, capture_output=True, text=True, timeout=90)
    log.write_text(completed.stdout + completed.stderr, encoding="utf-8")
    return completed


def asset_report(node, file, role, clips, out):
    command = [node, str(HERE / "glb_review.cjs"), str(file), role, *clips]
    process = run_command(command, out / f"{role}-preflight.log")
    if process.returncode not in (0, 1):
        raise ValueError(f"{role} preflight failed. See {role}-preflight.log")
    result = json.loads(process.stdout)
    write(out / f"{role}-glb.json", result)
    return result


def play(godot, fixture, mode, out, *, visual=False):
    key = "visual" if visual else mode
    report = out / f"{key}.json"
    display = ["--rendering-method", "mobile", "--resolution", "960x600"] if visual else ["--headless"]
    capture = [f"--stills={out / 'stills'}"] if visual else []
    command = [
        godot, "--path", str(PROJECT), *display, "--fixed-fps", "60",
        "--script", str(HERE / "playtest.gd"), "--", f"--fixture={fixture}",
        f"--mode={mode}", f"--report={report}", *capture,
    ]
    error_log = out / f"{key}.log"
    result = run_command(command, error_log)
    if not report.is_file():
        raise ValueError(f"Godot produced no report for {key}. See {error_log.name}")
    doc = read(report)
    if result.returncode not in (0, 1) or bool(doc["pass"]) != (result.returncode == 0):
        raise ValueError(f"Godot result disagrees with {report.name}")
    if re.search(r"(?m)^(SCRIPT ERROR|ERROR):", result.stdout + result.stderr):
        raise ValueError(f"Godot logged an error. See {error_log.name}")
    return doc


def review(args):
    fixture = args.fixture.resolve(strict=True)
    spec = read(fixture)
    if spec.get("schema") != 1:
        raise ValueError("Unsupported fixture")
    files = {key: (fixture.parent / spec[key]).resolve(strict=True) for key in ("scene", "character", "route")}
    hashes = {"fixture": digest(fixture), **{key: digest(value) for key, value in files.items()}}
    previous = read(args.baseline)["inputs_sha256"] if args.baseline else {}
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema": 1,
        "type": "desktop_playtest_evidence",
        "inputs_sha256": hashes,
        "changed_inputs": changed_inputs(previous, hashes),
        "asset_reports": {},
        "runs": {},
        "stills": [],
        "pass": False,
    }
    try:
        for role in ("scene", "character"):
            clips = sorted(set(spec["clips"].values())) if role == "character" else []
            asset = asset_report(args.node, files[role], role, clips, out)
            if asset["sha256"] != hashes[role]:
                raise ValueError(f"{role} changed during review")
            filename = f"{role}-glb.json"
            manifest["asset_reports"][role] = {"file": filename, "pass": asset["pass"], "sha256": digest(out / filename)}
        if not all(item["pass"] for item in manifest["asset_reports"].values()):
            return 1
        modes = [(mode, False) for mode in SCENARIOS]
        if args.visual:
            modes.append(("reference", True))
        for mode, visual in modes:
            result = play(args.godot, fixture, mode, out, visual=visual)
            if result["inputs_sha256"] != hashes:
                raise ValueError("Inputs changed between asset validation and replay")
            label = "visual" if visual else mode
            filename = label + ".json"
            manifest["runs"][label] = {"file": filename, "pass": result["pass"], "sha256": digest(out / filename)}
            if visual:
                reference = read(out / "reference.json")
                fields = ("arrived_tick", "ordered_checkpoint_ticks", "support_at_goal", "moved_m", "camera")
                if any(result[key] != reference[key] for key in fields):
                    raise ValueError("Visual replay differs from the headless reference")
                for event in result["checkpoints"]:
                    frame = out / "stills" / event["still"]
                    manifest["stills"].append({
                        "id": event["id"], "tick": event["tick"], "file": f"stills/{frame.name}",
                        "sha256": digest(frame),
                    })
        manifest["pass"] = all(item["pass"] for item in manifest["runs"].values())
        return 0 if manifest["pass"] else 1
    finally:
        write(out / "review.json", manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--godot", default="godot")
    parser.add_argument("--node", default="node")
    parser.add_argument("--baseline", type=Path, help="Prior review.json for input comparison")
    parser.add_argument("--visual", action="store_true", help="Also capture stills during a visible replay")
    args = parser.parse_args()
    try:
        return review(args)
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
