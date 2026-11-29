#!/usr/bin/env python3
"""Download only required CC0 material maps, record actual content hashes."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "pbr_downloaded"
ASSETS = {"brick": "Bricks075B", "stone": "Bricks100", "road": "Asphalt019"}
MAPS = {"albedo": "Color", "normal_gl": "NormalGL", "roughness": "Roughness"}
lock = json.loads((ROOT / 'tools/materials/recipe.json').read_text())['materials']
OUT.mkdir(parents=True, exist_ok=True)
manifest = {}
with tempfile.TemporaryDirectory() as tmp:
    for label, asset in ASSETS.items():
        name = f"{asset}_1K-JPG.zip"
        url = f"https://ambientcg.com/get?file={name}"
        archive = Path(tmp) / name
        subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--max-time", "180", "--user-agent", "GothamLivingCity/0.4 (CC0 asset fetch)", url, "-o", str(archive)], check=True)
        record = {"source": f"https://ambientcg.com/view?id={asset}", "download": url, "license": "CC0-1.0", "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "files": {}}
        with zipfile.ZipFile(archive) as z:
            for role, suffix in MAPS.items():
                matches = [i for i in z.infolist() if Path(i.filename).name.lower().endswith(f"_{suffix.lower()}.jpg")]
                if len(matches) != 1 or matches[0].file_size > 16 * 1024 * 1024:
                    raise RuntimeError(f"Unexpected {asset} archive: {role}: {matches}")
                data = z.read(matches[0])
                if not data.startswith(b"\xff\xd8"):
                    raise RuntimeError(f"Invalid JPEG: {asset} {role}")
                if hashlib.sha256(data).hexdigest() != lock[label]["hashes"][role]:
                    raise RuntimeError(f"Unapproved source texture: {label}/{role}")
                dest = OUT / f"{label}_{role}.jpg"
                dest.write_bytes(data)
                record["files"][dest.name] = hashlib.sha256(data).hexdigest()
        manifest[label] = record
        print(f"Fetched {asset}: {len(record['files'])} maps")
(OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n")

subprocess.run([sys.executable, str(ROOT / "tools/materials/studio.py")], check=True)
