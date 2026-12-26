"""Fail once, before the calibration matrix, if pinned inputs are unavailable."""
import argparse
import json
from pathlib import Path


def check(lock, pages):
    artifacts = [a for page in pages for a in page["artifacts"]]
    missing = []
    for name, key in (("gotham-runtime-assets", "runtime_artifact_id"),
                      ("gotham-material-lab", "lab_artifact_id")):
        matches = [a for a in artifacts if a["name"] == name and a["id"] == lock[key]]
        if len(matches) != 1 or matches[0].get("expired") is not False:
            missing.append(f"{name} (id {lock[key]})")
        elif sum(a["name"] == name and a.get("expired") is False for a in artifacts) != 1:
            missing.append(f"{name} (ambiguous name)")
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lock", type=Path)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    lock = json.loads(args.lock.read_text())
    missing = check(lock, json.loads(args.artifacts.read_text()))
    if missing:
        print(f"BLOCKED_REFERENCE: run {lock['run_id']}: " + ", ".join(missing))
        print("Recover reviewed inputs; see docs/LIGHTING_STUDIO.md#reference-recovery")
        return 1
    print("Locked reference artifacts available; byte verification still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
