"""Package exact validated prepared street bytes for a local runtime candidate.
Raw GLB and PNG are stored with .bin suffix to prevent Godot import rewriting.
Not APK signing, release, or owner artistic acceptance.
"""
import argparse, hashlib, json, re, shutil, os, tempfile, zipfile
from pathlib import PurePosixPath
from pathlib import Path
from factory_world import validate_geography, verify

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def copy_verified(src,dst,h):
    if digest(src)!=h:raise ValueError('digest mismatch '+str(src))
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    if digest(dst)!=h:raise ValueError('copy mismatch '+str(dst))

def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_file(root, rel):
    require(isinstance(rel, str) and rel and "\\" not in rel, "unsafe file path")
    path = PurePosixPath(rel)
    require(not path.is_absolute() and path.as_posix() == rel and ".." not in path.parts and rel != ".", "unsafe file path: " + rel)
    current = root
    for part in path.parts:
        current = current / part
        require(not current.is_symlink(), "symlink not permitted: " + rel)
    require(current.is_file(), "missing file: " + rel)
    return current


def inventory(root):
    result = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), "unexpected symlink: " + str(path))
        if path.is_file():
            result.add(path.relative_to(root).as_posix())
    return result


def verify_inventory(root, manifest, manifest_name):
    files = manifest["files"]
    require(isinstance(files, dict) and files, "empty file inventory")
    require(set(files) == inventory(root) - {manifest_name}, "file inventory differs")
    total = 0
    for name, value in files.items():
        require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "invalid digest: " + name)
        path = checked_file(root, name)
        require(digest(path) == value, "digest mismatch: " + name)
        total += path.stat().st_size
    require(total == manifest["bytes"], "byte count differs")
    return files


def verify_bundle(bundle, root=None, style_path=None):
    """Verify packed raw assets, their exact nested references, and optionally source identity."""
    bundle = bundle.resolve()
    m = read(checked_file(bundle, "bundle.json"))
    require(m.get("schema") == 1 and m.get("scope") == "diagnostic_runtime_candidate" and m.get("release_authorized") is False, "not a diagnostic bundle")
    files = verify_inventory(bundle, m, "bundle.json")
    layout = read(checked_file(bundle, "runtime-layout.json"))
    validate_geography(layout, read(checked_file(bundle, "style.json")))
    explicit = "geography" in layout
    factory = layout["factory"]
    pack = read(checked_file(bundle, "surface-pack/manifest.json")) if "surface_pack" in layout or not explicit else None
    field = read(checked_file(bundle, "light-field.json")) if "light-field.json" in files or not explicit else None
    require(factory.get("schema") == 1 and factory.get("fallback_allowed") is False and factory.get("release_authorized") is False, "invalid factory contract")
    require(m["layout_sha256"] == files["runtime-layout.json"], "layout identity differs")
    expected = {name: files[name] for name in ("runtime-layout.json", "style.json")}
    if pack is not None:
        require(pack["recipe_sha256"] == layout["surface_pack"]["recipe_sha256"]
                and pack["producer_sha256"] == layout["surface_pack"]["producer_sha256"], "surface identity differs")
        expected["surface-pack/manifest.json"] = files["surface-pack/manifest.json"]
    if field is not None:
        require(field["layout_sha256"] == m["layout_sha256"], "layout/field identity differs")
        expected["light-field.json"] = files["light-field.json"]
    def add(name, value):
        require(name not in expected, "duplicate bundle resource: " + name)
        expected[name] = value
    def basename(name):
        require(isinstance(name, str) and PurePosixPath(name).name == name and name not in (".", "..") and "\\" not in name, "invalid asset filename")
        return name
    if "presentation" in layout:
        entry = layout["presentation"]
        require(isinstance(entry, dict), "invalid presentation binding")
        add("art-direction.json", entry.get("authoring_sha256"))
        add("street-presentation.json", entry.get("profile_sha256"))
    for asset, h in factory["residual_glbs"].items():
        add(basename(asset) + ".glb.bin", h)
    resources = factory["resources"]
    require(set(resources) == {row["asset"] for row in factory["instances"]}, "prepared placement/resource mismatch")
    require(set(factory["residual_glbs"]) == {row["asset"] for row in layout["entities"]}, "residual placement/resource mismatch")
    for asset, value in resources.items():
        add(basename(asset) + ".glb.bin", value["glb_sha256"])
    if pack is not None:
        for tile in pack["tiles"].values():
            require(set(tile["maps"]) == {"albedo", "normal", "orm"}, "incomplete tile")
            for value in tile["maps"].values():
                add("surface-pack/" + basename(value["file"]) + ".bin", value["sha256"])
        for value in pack["signs"].values():
            add("surface-pack/" + basename(value["file"]) + ".bin", value["sha256"])
    if field is not None:
        require(set(field["files"]) == {"light_north", "light_south", "wet_mask"}, "incomplete light field")
        for value in field["files"].values():
            add(basename(value["file"]) + ".bin", value["sha256"])
    require(expected == files, "bundle inventory disagrees with nested resource declarations")
    if root is not None:
        source_hashes = factory["source_hashes"]
        require(source_hashes and all(digest(checked_file(root, name)) == h for name, h in source_hashes.items()), "stale factory source")
        require(style_path is not None, "explicit style path required for source verification")
        require(digest(checked_file(root, style_path)) == files["style.json"], "stale style")
        if field is not None:
            require(digest(checked_file(root, "tools/materials/bake_street_light_field.py")) == field["producer_sha256"], "stale light-field producer")
    return m


# The source project is intentionally not changed: its default preview and independent
# Weather Studio project remain intact. This is a materialized review, never a release.
REVIEW_FILES = (
    "assets/app_icon.svg", "city/cinematic_street.tscn", "city/cinematic_street.gd",
    "city/first_street_world.gd", "engine/lighting/day_cycle.gd", "engine/camera/avenue_route.gd",
    "shaders/stylized_noir.gdshader", "tools/visual/capture_first_street.gd",
    "weather-studio/addons/weather_studio/effects/cinematic_snow.gd",
    "weather-studio/addons/weather_studio/shaders/cinematic_snow.gdshader",
    "weather-studio/addons/weather_studio/shaders/atmosphere_sky.gdshader",
    "weather-studio/addons/weather_studio/core/weather_state.gd",
    "weather-studio/addons/weather_studio/core/surface_weather_memory.gd",
    "weather-studio/addons/weather_studio/core/city_weather.gd",
)
REVIEW_SCENE = 'run/main_scene="res://city/cinematic_street.tscn"'
REVIEW_MANIFEST = "review-manifest.json"


def stage_review(root, bundle, out, style_path):
    root, bundle, out = root.resolve(), bundle.resolve(), out.resolve()
    require(not out.exists(), "new review directory required")
    m = verify_bundle(bundle, root, style_path)
    # The closed set is intentionally small. Missing/ignored weather scripts and stale
    # source pins fail before the viewer is run. No Android export preset is copied.
    project = checked_file(root, "project.godot").read_text(encoding="utf-8")
    require(project.count('run/main_scene="res://city/preview.tscn"') == 1, "unexpected source main scene")
    require('renderer/rendering_method="mobile"' in project and 'renderer/rendering_method.mobile="mobile"' in project, "Mobile configuration required")
    project = project.replace('run/main_scene="res://city/preview.tscn"', REVIEW_SCENE)
    out.mkdir(parents=True)
    try:
        entries = {}
        for name in REVIEW_FILES:
            src = checked_file(root, name)
            h = digest(src)
            copy_verified(src, out / name, h)
            entries[name] = h
        (out / "project.godot").write_text(project, encoding="utf-8")
        entries["project.godot"] = digest(out / "project.godot")
        for name, h in {**m["files"], "bundle.json": digest(bundle / "bundle.json")}.items():
            dest = "assets/generated/street/" + name
            copy_verified(checked_file(bundle, name), out / dest, h)
            entries[dest] = h
        result = {"schema": 1, "scope": "local_mobile_review_only", "release_authorized": False,
                  "renderer_requested": "mobile", "renderer_verified": False,
                  "source_project_sha256": digest(root / "project.godot"),
                  "bundle_manifest_sha256": digest(bundle / "bundle.json"),
                  "files": entries, "bytes": sum((out / n).stat().st_size for n in entries)}
        (out / REVIEW_MANIFEST).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        verify_review(out, root, style_path)
        return result
    except BaseException:
        shutil.rmtree(out)
        raise


def verify_review(out, root=None, style_path=None):
    out = out.resolve()
    m = read(checked_file(out, REVIEW_MANIFEST))
    require(m.get("schema") == 1 and m.get("scope") == "local_mobile_review_only" and m.get("release_authorized") is False and m.get("renderer_verified") is False and m.get("renderer_requested") == "mobile", "invalid review contract")
    files = verify_inventory(out, m, REVIEW_MANIFEST)
    project = checked_file(out, "project.godot").read_text(encoding="utf-8")
    require(REVIEW_SCENE in project and 'renderer/rendering_method="mobile"' in project and 'renderer/rendering_method.mobile="mobile"' in project, "incorrect review startup")
    bundle = out / "assets/generated/street"
    nested = verify_bundle(bundle, root, style_path)
    require(m["bundle_manifest_sha256"] == digest(bundle / "bundle.json"), "wrong embedded bundle")
    expected = set(REVIEW_FILES) | {"project.godot"} | {"assets/generated/street/" + p for p in [*nested["files"], "bundle.json"]}
    require(set(files) == expected, "unexpected review files")
    if root is not None:
        require(m["source_project_sha256"] == digest(checked_file(root, "project.godot")), "stale source project")
        require(all(files[p] == digest(checked_file(root, p)) for p in REVIEW_FILES), "stale review source")
        require(project == (root / "project.godot").read_text(encoding="utf-8").replace('run/main_scene="res://city/preview.tscn"', REVIEW_SCENE), "unexpected project configuration changes")
    return m


def package(root,source,out,kit,layout_path,bindings,style_path,capture):
    root=root.resolve();source=source.resolve();out=out.resolve()
    if out.exists():raise ValueError('new output directory required')
    verify(root,source,kit,layout_path,bindings,style_path,capture)
    layout=read(source/'runtime-layout.json');rec=layout['factory']
    explicit='geography' in layout
    pack=read(source/'surface-pack/manifest.json') if 'surface_pack' in layout or not explicit else None
    field=read(source/'light-field.json') if (source/'light-field.json').is_file() or not explicit else None
    if field is not None:
        require(field['layout_sha256']==digest(source/'runtime-layout.json'), 'stale light field')
    if pack is not None:
        require(pack['recipe_sha256']==layout['surface_pack']['recipe_sha256'] and pack['producer_sha256']==layout['surface_pack']['producer_sha256'], 'stale surface pack')
    entries={}
    def add(src,rel,h=None):
        h=h or digest(src);copy_verified(src,out/rel,h);entries[rel]=h
    add(source/'runtime-layout.json','runtime-layout.json');add(checked_file(root,style_path),'style.json')
    for asset,h in rec['residual_glbs'].items():add(source/(asset+'.glb'),asset+'.glb.bin',h)
    for asset,v in rec['resources'].items():add(source/(asset+'.glb'),asset+'.glb.bin',v['glb_sha256'])
    if pack is not None:
        add(source/'surface-pack/manifest.json','surface-pack/manifest.json')
        for t in pack['tiles'].values():
            for v in t['maps'].values():add(source/'surface-pack'/v['file'],'surface-pack/'+v['file']+'.bin',v['sha256'])
        for v in pack['signs'].values():add(source/'surface-pack'/v['file'],'surface-pack/'+v['file']+'.bin',v['sha256'])
    if field is not None:
        add(source/'light-field.json','light-field.json')
        for v in field['files'].values():add(source/v['file'],v['file']+'.bin',v['sha256'])
    result={'schema':1,'scope':'diagnostic_runtime_candidate','release_authorized':False,'files':entries,'bytes':sum((out/p).stat().st_size for p in entries),'layout_sha256':entries['runtime-layout.json']}
    (out/'bundle.json').write_text(json.dumps(result,indent=2)+'\n');verify_bundle(out,root,style_path);print('STREET_BUNDLE_PASS',len(entries),result['bytes'])

def write_zip(bundle, destination):
    """Publish a deterministic data-only transport; never include review scripts."""
    bundle = bundle.resolve()
    m = verify_bundle(bundle)
    require("geography" not in read(bundle / "runtime-layout.json"),
            "geography bundles require a compatible viewer; use local review")
    files = {**m["files"], "bundle.json": digest(bundle / "bundle.json")}
    require(len(files) <= 513 and sum((bundle / n).stat().st_size for n in files) <= 96 << 20, "expanded transport limit")
    destination = destination.resolve()
    require(not destination.exists() and not destination.is_relative_to(bundle), "new external ZIP path required")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".bundle-", suffix=".zip", dir=destination.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name in sorted(files):
                require(re.fullmatch(r"(?:surface-pack/)?[a-zA-Z0-9_.@-]+\.(?:json|glb\.bin|png\.bin)", name) and ".." not in name, "invalid transport path")
                data = checked_file(bundle, name).read_bytes()
                require(data and hashlib.sha256(data).hexdigest() == files[name], "transport input changed")
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100600 << 16
                z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        require(0 < Path(temp).stat().st_size <= 64 << 20, "transport size limit")
        with zipfile.ZipFile(temp) as z:
            require(set(z.namelist()) == set(files) and len(z.namelist()) == len(files), "transport inventory")
            require(all(hashlib.sha256(z.read(n)).hexdigest() == h for n,h in files.items()), "transport digest")
        os.link(temp, destination)
    finally:
        Path(temp).unlink(missing_ok=True)
    return {"sha256": digest(destination), "bytes": destination.stat().st_size, "files": len(files)}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path, nargs="?")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--verify-bundle", action="store_true")
    modes.add_argument("--stage-review", action="store_true")
    modes.add_argument("--verify-review", action="store_true")
    p.add_argument("--style", required=True)
    p.add_argument("--kit")
    p.add_argument("--layout")
    p.add_argument("--bindings")
    p.add_argument("--capture")
    p.add_argument("--zip", type=Path)
    a = p.parse_args()
    if a.zip and (a.verify_bundle or a.verify_review or a.stage_review):
        p.error("--zip is only valid for package production")
    root = Path(__file__).resolve().parents[2]
    if a.verify_bundle or a.verify_review:
        if a.out is not None:
            p.error("verification takes one directory")
        m = verify_review(a.source, root, a.style) if a.verify_review else verify_bundle(a.source, root, a.style)
        print("STREET_REVIEW_PASS" if a.verify_review else "STREET_BUNDLE_PASS", len(m["files"]), m["bytes"])
    elif a.out is None:
        p.error("output directory is required")
    elif a.stage_review:
        m = stage_review(root, a.source, a.out, a.style)
        print("STREET_REVIEW_PASS", len(m["files"]), m["bytes"], "Mobile not run; no release authorization")
    else:
        if not all((a.kit, a.layout, a.bindings, a.capture)):
            p.error("package production requires explicit kit, layout, bindings and capture")
        if a.zip and "geography" in read(a.source / "runtime-layout.json"):
            p.error("geography bundles require a compatible viewer; build a local review without --zip")
        package(root, a.source, a.out, a.kit, a.layout, a.bindings, a.style, a.capture)
        if a.zip:
            print(json.dumps(write_zip(a.out, a.zip), sort_keys=True))
