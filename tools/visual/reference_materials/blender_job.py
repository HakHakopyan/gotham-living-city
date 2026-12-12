"""Run a material-authoring job in Blender background mode."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import projection
import texture_atlas


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified(entry, root, confined=False):
    path = (root / entry["path"]).resolve()
    if confined and not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path leaves the sample directory: {path}")
    if digest(path) != entry["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return path


def project(scene, mesh, job, root, out):
    report_path = verified(job["samples"], root)
    report = json.loads(report_path.read_text())
    if report["schema"] != 1 or report["treatment"] != "observed_srgb_with_source_lighting":
        raise ValueError("Expected a material samples report")
    views = []
    used_samples = set()
    for entry in job["views"]:
        camera = scene.objects[entry["camera"]]
        sample_id = entry["sample"]
        sample = report["samples"][sample_id]
        if camera.type != "CAMERA" or camera.data.type != "ORTHO":
            raise ValueError(f"Expected an orthographic camera: {camera.name}")
        if sample["role"] != "surface":
            raise ValueError(f"Expected a surface sample: {sample_id}")
        if sample_id in used_samples or any(view[0] == camera for view in views):
            raise ValueError("Each projection camera and surface sample must occur once")
        if entry["alignment"] not in {"bounds", "frame"}:
            raise ValueError("Alignment must be bounds or frame")
        path = verified(sample["texture"], report_path.parent, confined=True)
        views.append((camera, path, sample, entry["alignment"]))
        used_samples.add(sample_id)
    if not views:
        raise ValueError("Provide at least one projection view")
    projection.apply(mesh, views, job["fallback_srgb"])
    texture_atlas.prepare_render(scene)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "projection.blend"))
    return {"treatment": report["treatment"], "views": job["views"]}


def bake(scene, mesh, job, root, out):
    size = job["size"]
    if type(size) is not int or not 64 <= size <= 4096:
        raise ValueError("Atlas size must be an integer in [64, 4096]")
    max_faces = job.get("max_faces")
    if max_faces is not None and (type(max_faces) is not int or max_faces < 4):
        raise ValueError("max_faces must be an integer >= 4")
    source_color = job.get("source_color", "projection")
    if source_color not in ("projection", "authored_base_color"):
        raise ValueError("source_color must be projection or authored_base_color")
    texture_atlas.bake(scene, mesh, size, max_faces, source_color, out)
    return {"size": size, "faces": len(mesh.data.polygons), "source_color": source_color,
            "treatment": ("projected_reference_with_source_lighting" if source_color == "projection"
                          else "authored_base_color")}


def review(scene, mesh, job, root, out):
    receipt = verified(job["atlas_receipt"], root)
    atlas = json.loads(receipt.read_text())
    if (atlas["schema"], atlas["stage"], atlas["object"]) != (1, "bake", mesh.name):
        raise ValueError("Expected the bake receipt for the selected mesh")
    if atlas["files"]["atlas.blend"] != job["scene"]["sha256"]:
        raise ValueError("Scene does not match the bake receipt")
    texture = None
    has_external_candidate = "candidate_obj" in job or "candidate_texture" in job
    if has_external_candidate:
        baseline = verified({"path": "input.obj", "sha256": atlas["files"]["input.obj"]}, receipt.parent)
        candidate = verified(job["candidate_obj"], root)
        texture = verified(job["candidate_texture"], root)
        texture_atlas.check_obj(baseline, candidate, texture)
    camera = scene.objects[job["camera"]]
    if camera.type != "CAMERA":
        raise ValueError(f"Expected a camera: {camera.name}")
    texture_atlas.compare(scene, mesh, camera, texture, out)
    return {"status": "CANDIDATE" if has_external_candidate else "BASELINE_ONLY",
            "camera": camera.name, "method": job["method"] if has_external_candidate else "baked_atlas"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("project", "bake", "review"))
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    started = time.monotonic()
    path = args.job.resolve()
    job = json.loads(path.read_text())
    if not isinstance(job, dict) or job["schema"] != 1:
        raise ValueError("Expected a material job with schema 1")
    source = verified(job["scene"], path.parent)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    mesh = scene.objects[job["object"]]
    if mesh.type != "MESH" or not mesh.data.polygons or mesh.mode != "OBJECT":
        raise ValueError(f"Expected a mesh in object mode: {mesh.name}")

    out = args.out.resolve()
    out.mkdir()
    try:
        stage = {"project": project, "bake": bake, "review": review}[args.stage]
        receipt = stage(scene, mesh, job, path.parent, out)
        files = {path.name: digest(path) for path in sorted(out.iterdir()) if path.is_file()}
        receipt.update(schema=1, stage=args.stage, object=mesh.name,
                       blender=bpy.app.version_string, job_sha256=digest(path),
                       seconds=round(time.monotonic() - started, 3), files=files)
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    except Exception:
        shutil.rmtree(out)
        raise


if __name__ == "__main__":
    main()
