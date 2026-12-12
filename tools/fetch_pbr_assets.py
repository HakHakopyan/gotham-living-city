#!/usr/bin/env python3
"""Acquire exact locked CC0 source maps, then regenerate derived materials."""
import argparse
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "pbr_downloaded"
SEED = ROOT / "build" / "material-source-seed" / "pbr_downloaded"
MAPS = {"albedo": "Color", "normal_gl": "NormalGL", "roughness": "Roughness"}
LIMIT = 16 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def urls(asset):
    return (f"https://ambientcg.com/view?id={asset}",
            f"https://ambientcg.com/get?file={asset}_1K-JPG.zip")

def verify_map(data, expected, label):
    if not 0 < len(data) <= LIMIT or not data.startswith(b"\xff\xd8") or digest(data) != expected:
        raise ValueError(f"Unapproved source texture: {label}")

def read_seed(seed, lock, assets=None):
    if assets is None:
        assets = {label: row["asset"] for label,row in lock.items()}
    """Read only nine approved JPEGs and original provenance; never reuse generated assets."""
    if seed.is_symlink() or seed.parent.is_symlink():
        raise ValueError("Symlink in material seed")
    def read(name):
        p = seed / name
        if p.is_symlink() or not p.is_file() or not 0 < p.stat().st_size <= LIMIT:
            raise ValueError(f"Invalid seed file: {name}")
        return p.read_bytes()
    provenance = read("provenance.json")
    manifest = json.loads(provenance)
    if set(manifest) != set(assets):
        raise ValueError("Unexpected seed material sets")
    data = {}
    for label, asset in assets.items():
        record = manifest[label]
        source, url = urls(asset)
        expected = {f"{label}_{role}.jpg": lock[label]["hashes"][role] for role in MAPS}
        if (record.get("source") != source or record.get("download") != url
                or record.get("license") != "CC0-1.0"
                or not re.fullmatch(r"[0-9a-f]{64}", record.get("archive_sha256", ""))
                or record.get("files") != expected):
            raise ValueError(f"Unapproved seed provenance: {label}")
        for name, sha in expected.items():
            raw = read(name)
            verify_map(raw, sha, name)
            data[name] = raw
    return data, provenance

def fetch_online(lock):
    assets = {label: row["asset"] for label,row in lock.items()}
    manifest, data = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for label, asset in assets.items():
            source, url = urls(asset)
            archive = Path(tmp) / f"{asset}_1K-JPG.zip"
            subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--connect-timeout", "20",
                            "--max-time", "180", "--user-agent", "GothamLivingCity/0.4 (CC0 asset fetch)",
                            url, "-o", str(archive)], check=True)
            record = {"source": source, "download": url, "license": "CC0-1.0",
                      "archive_sha256": digest(archive.read_bytes()), "files": {}}
            with zipfile.ZipFile(archive) as z:
                for role, suffix in MAPS.items():
                    matches = [i for i in z.infolist() if Path(i.filename).name.lower().endswith(f"_{suffix.lower()}.jpg")]
                    if len(matches) != 1 or matches[0].file_size > LIMIT:
                        raise ValueError(f"Unexpected {asset} archive: {role}")
                    raw = z.read(matches[0])
                    name = f"{label}_{role}.jpg"
                    verify_map(raw, lock[label]["hashes"][role], name)
                    data[name] = raw
                    record["files"][name] = digest(raw)
            manifest[label] = record
            print(f"Fetched {asset}: {len(record['files'])} maps")
    return data, (json.dumps(manifest, indent=2) + "\n").encode()

def selection_plan(lock, selected):
    missing = set(selected) - lock.keys()
    if missing:
        raise ValueError("Unknown material: " + ", ".join(sorted(missing)))
    rows = []
    for label in sorted(set(selected) if selected else lock.keys()):
        entry = lock[label]
        asset = entry["asset"]
        source, download = urls(asset)
        rows.append({
            "material": label, "source_asset": asset, "source": source, "download": download,
            "license": "CC0-1.0", "archive_variant": "1K-JPG", "dimensions_px": entry["size"],
            "maps": {role: entry["hashes"][role] for role in MAPS},
        })
    return {"schema": 1, "type": "material_source_plan", "selection": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="store_true", help="Print source metadata without downloading")
    parser.add_argument("--material", action="append", default=[], help="Select a locked label with --plan")
    args = parser.parse_args()
    lock = json.loads((ROOT / "tools/materials/recipe.json").read_text())["materials"]
    if args.plan:
        try:
            print(json.dumps(selection_plan(lock, args.material), indent=2))
        except ValueError as error:
            parser.error(str(error))
        return
    if args.material:
        parser.error("--material requires --plan")
    mode = os.environ.get("GOTHAM_MATERIAL_SOURCE_SEED", "")
    if mode == "1":
        # Bad seed is a hard failure, not a reason to silently change the source.
        data, provenance = read_seed(SEED, lock)
        print(f"Verified locked material source seed: {len(data)} maps")
    elif mode == "":
        data, provenance = fetch_online(lock)
    else:
        raise ValueError("Invalid GOTHAM_MATERIAL_SOURCE_SEED value")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, raw in data.items():
        (OUT / name).write_bytes(raw)
    (OUT / "provenance.json").write_bytes(provenance)
    subprocess.run([sys.executable, str(ROOT / "tools/materials/studio.py")], check=True)

if __name__ == "__main__":
    main()
