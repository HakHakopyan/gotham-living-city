"""Verify the central component lock against the exact checked-out source bytes.

Local snapshots are an explicit transitional layout, not external releases.
Git blob SHA-1 is used to match the pinned Git object IDs; the release evidence
also records SHA-256 for every resolved file.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ID = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
SHA = re.compile(r"^[0-9a-f]{40}$")
REQUIRED = {"materials", "render", "quality", "core", "runtime", "world_definition"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def blob_id(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def read_file(root, rel):
    p = Path(rel)
    require(not p.is_absolute() and p.as_posix()==rel and ".." not in p.parts
            and "\\" not in rel and rel not in ("", "."), f"Unsafe path {rel}")
    f = root
    for part in p.parts:
        f = f/part
        require(not f.is_symlink(), f"Symlink not allowed: {rel}")
    require(f.is_file(), f"Missing file: {rel}")
    return f.read_bytes()

def resolve(root, lock):
    require(lock["schema"]==1 and lock["layout"]=="local_snapshot", "Unsupported component layout")
    items=lock["components"]
    components={}
    owners={}
    for c in items:
        mid=c["id"]
        require(ID.fullmatch(mid) and mid not in components, f"Duplicate/invalid component: {mid}")
        require(VERSION.fullmatch(c["version"]) and c["contract"]==1, f"Invalid version/contract: {mid}")
        require(c["source"]["kind"]=="local" and SHA.fullmatch(c["source"]["base_commit"]), f"Invalid source: {mid}")
        require(bool(c["files"]), f"No files: {mid}")
        components[mid]=c
        for rel,expected in c["files"].items():
            require(rel not in owners and SHA.fullmatch(expected), f"Duplicate/invalid file: {rel}")
            owners[rel]=mid
    require(set(components)==REQUIRED, "Missing or unexpected component")
    visiting=set()
    done=set()
    order=[]
    def visit(mid):
        require(mid in components, f"Unknown dependency: {mid}")
        require(mid not in visiting, f"Dependency cycle: {mid}")
        if mid in done:
            return
        visiting.add(mid)
        for dep,version in components[mid]["dependencies"].items():
            visit(dep)
            require(version==components[dep]["version"], f"Incompatible dependency: {mid} requires {dep}@{version}")
        visiting.remove(mid)
        done.add(mid)
        order.append(mid)
    for mid in sorted(components):
        visit(mid)
    # Detect accidental unowned additions to existing component source areas.
    tracked=set()
    for folder in ("tools/blender","tools/materials","tools/visual","sdk/cmd/gotham","sdk/worlddefinition","world-definition","city","engine","shaders","tests"):
        for p in (root/folder).rglob("*"):
            if p.is_file() and p.suffix in (".py",".go",".gd",".gdshader",".tscn",".json",".cjs"):
                tracked.add(p.relative_to(root).as_posix())
    tracked.update(("tools/fetch_pbr_assets.py","sdk/go.mod","assets/materials/catalog.json","project.godot","export_presets.cfg","assets/app_icon.svg"))
    # Exact adopted diagnostic runtime resources from the portable addon.
    # No lab, test or other research source is admitted to the production lock.
    tracked.update((
        "weather-studio/addons/weather_studio/effects/cinematic_snow.gd",
        "weather-studio/addons/weather_studio/shaders/cinematic_snow.gdshader",
        "weather-studio/addons/weather_studio/core/weather_state.gd",
        "weather-studio/addons/weather_studio/core/surface_weather_memory.gd",
        "weather-studio/addons/weather_studio/core/city_weather.gd",
        "weather-studio/addons/weather_studio/shaders/atmosphere_sky.gdshader",
    ))
    require(tracked==set(owners), f"Unowned or unexpected component files: {sorted(tracked^set(owners))}")
    report=[]
    for mid in order:
        c=components[mid]
        actual={}
        for rel,expected in sorted(c["files"].items()):
            data=read_file(root,rel)
            require(blob_id(data)==expected, f"Component {mid}@{c['version']} changed without a lock update: {rel}")
            actual[rel]=hashlib.sha256(data).hexdigest()
        report.append({"id":mid,"version":c["version"],"contract":c["contract"],"source":c["source"],"dependencies":c["dependencies"],"sha256":actual})
    return {"schema":1,"layout":lock["layout"],"components":report,"note":"Local source snapshots, not independently published packages."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    raw=(ROOT/"components.lock.json").read_bytes()
    report=resolve(ROOT,json.loads(raw))
    report["lock_sha256"]=hashlib.sha256(raw).hexdigest()
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("Verified "+", ".join(c["id"]+"@"+c["version"] for c in report["components"]))
if __name__=="__main__":
    main()
