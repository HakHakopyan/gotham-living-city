"""Render two Blender scenes through the same cameras fitted to a Definition reference."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import bpy
from mathutils import Vector

if __package__:
    from .geometry import index_objects, object_by_id
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from geometry import index_objects, object_by_id


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def point(scene, binding):
    if isinstance(binding, dict):
        return object_by_id(index_objects(scene.objects), binding["object_id"]).matrix_world.translation.copy()
    if isinstance(binding, str):
        return scene.objects[binding].matrix_world.translation.copy()
    return Vector(binding)


def fit_camera(scene, view, settings):
    left, top, right, bottom = view["crop_px"]
    origin = Vector((left, top))
    size = Vector((right - left, bottom - top))
    look = Vector(settings["direction"]).normalized()
    right_axis = Vector((0, 0, 1)).cross(look).normalized()
    if not right_axis.length:
        raise ValueError("Camera direction must have a horizontal component")
    up_axis = look.cross(right_axis)
    bindings = settings["landmarks"]
    reference = [Vector(view["landmarks_px"][key]) - origin for key in bindings]
    points = [point(scene, binding) for binding in bindings.values()]
    projected = [Vector((position.dot(right_axis), -position.dot(up_axis))) for position in points]
    if len(points) < 2:
        raise ValueError("Camera fit requires at least two landmarks")
    model_center = sum(projected, Vector((0, 0))) / len(points)
    ref_center = sum(reference, Vector((0, 0))) / len(points)
    spread = sum((xy - model_center).length_squared for xy in projected)
    if spread < 1e-10:
        raise ValueError("Camera fit has coincident landmarks")
    pixels_per_meter = sum((model - model_center).dot(ref - ref_center)
                           for model, ref in zip(projected, reference)) / spread
    if pixels_per_meter <= 0:
        raise ValueError("Camera faces the wrong way for the given landmarks")
    shift = ref_center - model_center * pixels_per_meter
    center = (size / 2 - shift) / pixels_per_meter
    depth = max(p.dot(look) for p in points) + settings.get("distance_m", 10)
    location = right_axis * center.x - up_axis * center.y + look * depth
    return {"size_px": list(size), "location_m": list(location), "direction": list(look),
            "ortho_scale_m": max(size) / pixels_per_meter, "pixels_per_meter": pixels_per_meter,
            "pixel_offset": list(shift)}


def measure(scene, view, settings, camera):
    look = Vector(camera["direction"])
    right_axis = Vector((0, 0, 1)).cross(look).normalized()
    up_axis = look.cross(right_axis)
    scale = camera["pixels_per_meter"]
    origin = Vector(view["crop_px"][:2])
    shift = Vector(camera["pixel_offset"])
    deltas = {}
    for key, bound in settings["landmarks"].items():
        position = point(scene, bound)
        projected = Vector((position.dot(right_axis), -position.dot(up_axis))) * scale + shift
        delta = projected + origin - Vector(view["landmarks_px"][key])
        deltas[key] = [round(x, 2) for x in delta]
    return deltas


def render(scene, camera, output):
    if scene.camera is None:
        raise ValueError("The review scene needs a camera and lighting")
    obj = scene.camera
    obj.parent = None
    obj.constraints.clear()
    obj.animation_data_clear()
    obj.data.animation_data_clear()
    obj.location = camera["location_m"]
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector(camera["direction"]).to_track_quat("Z", "Y")
    obj.scale = (1, 1, 1)
    obj.data.type = "ORTHO"
    obj.data.ortho_scale = camera["ortho_scale_m"]
    obj.data.shift_x = obj.data.shift_y = 0
    scene.render.use_border = False
    scene.render.use_sequencer = False
    scene.render.use_compositing = False
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.resolution_x, scene.render.resolution_y = map(int, camera["size_px"])
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


def comparison_page(folder, breakdown, scenes, reference_name):
    title = escape(breakdown.get("label", breakdown["definition_node"].rsplit("/", 1)[-1]))
    view_names = {"profile": "Сбоку", "front-quarter": "В три четверти", "front": "Спереди", "rear": "Сзади"}
    bx, by = breakdown["reference"]["image_size_px"]
    sections = []
    for key, record in scenes.items():
        left, top, right, bottom = breakdown["views"][key]["crop_px"]
        width, height = right - left, bottom - top
        natural = f"width:{100 * bx / width}%;left:{-100 * left / width}%;top:{-100 * top / height}%"
        panels = []
        pictures = {"Референс": (reference_name, f' style="{natural}"'),
                    "До": (f"{key}-baseline.png", ""), "После": (f"{key}-candidate.png", "")}
        for caption, (image, extra) in pictures.items():
            panels.append(f'<figure><figcaption>{caption}</figcaption><div class="frame" '
                          f'style="aspect-ratio:{width}/{height}"><img src="{image}" alt="{caption}"{extra}>'
                          '<div class="grid"></div><div class="area" hidden></div></div></figure>')
        options = ['<option value="">Выбрать деталь</option>']
        for part in breakdown["parts"]:
            region = part["regions_px"].get(key)
            if region:
                x, y, x1, y1 = region
                box = [100 * (x - left) / width, 100 * (y - top) / height,
                       100 * (x1 - x) / width, 100 * (y1 - y) / height]
                coords = ",".join(f"{n:.3f}" for n in box)
                description = escape(part.get("visible", ""), quote=True)
                name = escape(part["label"])
                options.append(f'<option value="{coords}" data-description="{description}">{name}</option>')
        controls = (f'<label><select aria-label="Деталь">{"".join(options)}</select></label>'
                    '<label><input type="checkbox"> Сетка</label><p class="observation" aria-live="polite"></p>')
        errors = " · ".join(f'{escape(name.replace("_", " "))} ({delta[0] + 0:g}, {delta[1] + 0:g})'
                            for name, delta in record["candidate_delta_px"].items())
        sections.append(f'<section><h2>{escape(view_names.get(key, key))}</h2>{controls}<div class="panels">{"".join(panels)}</div>'
                        f'<p>Смещения контрольных точек версии «после» в пикселях. {errors}</p></section>')
    page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Сравнение с референсом</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;background:#191c23;color:#f1eee9;
margin:auto;max-width:1450px;padding:24px;color-scheme:dark}section{margin:28px 0;padding:16px;background:#232730}
h1{font-size:clamp(20px,4vw,36px);overflow-wrap:anywhere}h2{margin-top:0;font-size:20px}
label{margin-right:20px}select{font:inherit;max-width:100%;padding:5px 8px}a{color:#ffd29b}
.panels{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
figure{margin:0}figcaption{padding:4px 0}.frame{position:relative;overflow:hidden;background:#30343c}
.frame img{width:100%;position:absolute;display:block}.grid,.area{position:absolute;pointer-events:none}
.grid{display:none;inset:0;background-image:linear-gradient(#fff5 1px,transparent 1px),
linear-gradient(90deg,#fff5 1px,transparent 1px);background-size:10% 10%}
.show-grid .grid{display:block}.area{border:2px solid #ffc07d;background:#ffc07d26}
@media(max-width:640px){.panels{grid-template-columns:1fr}}
</style>
"""
    script = """<script>
for (const section of document.querySelectorAll('section')) {
  const selector = section.querySelector('select');
  selector.onchange = () => {
    const [left, top, width, height] = selector.value.split(',').map(value => value + '%');
    const option = selector.selectedOptions[0];
    section.querySelector('.observation').textContent = option.dataset.description || '';
    for (const area of section.querySelectorAll('.area')) {
      area.hidden = !selector.value;
      if (!area.hidden) Object.assign(area.style, {left, top, width, height});
    }
  };
  section.querySelector('input').onchange = event =>
    section.classList.toggle('show-grid', event.target.checked);
}
</script></html>
"""
    lead = ("<p>Для «до» и «после» использована одна камера. Рамка детали показывает область "
            "референса на всех трёх изображениях. <a href='review.json'>Данные проверки</a></p>")
    (folder / "index.html").write_text(page + f"<h1>{title}</h1>" + lead + "".join(sections) + script,
                                      encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--breakdown", type=Path, required=True)
    parser.add_argument("--cameras", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--view", action="append", default=[], help="Render only these view IDs")
    parser.add_argument("--check-job", type=Path, help="Run the job's geometry checks before rendering")
    parser.add_argument("--changed", action="append", default=[], help="Limit checks to these part IDs")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    breakdown = read(args.breakdown)
    settings = read(args.cameras)
    if args.view:
        unknown = set(args.view) - settings.keys()
        if unknown:
            raise ValueError(f"Unknown camera views: {', '.join(sorted(unknown))}")
        settings = {key: value for key, value in settings.items() if key in args.view}
    if args.changed and not args.check_job:
        raise ValueError("--changed requires --check-job")
    source = args.breakdown.parent / breakdown["reference"]["path"]
    digest = sha(source)
    if digest != breakdown["reference"]["sha256"]:
        raise ValueError("Reference SHA-256 differs from the breakdown")
    if not settings or any(not re.fullmatch(r"[a-z0-9-]+", key) for key in settings):
        raise ValueError("Provide at least one valid view ID")
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    evidence = {"status": "diagnostic", "definition_node": breakdown["definition_node"],
                "blender": bpy.app.version_string, "reference_sha256": digest,
                "breakdown_sha256": sha(args.breakdown), "camera_input_sha256": sha(args.cameras),
                "tool_sha256": sha(Path(__file__)), "scenes": {}, "views": {}}
    checked_candidate = None
    if args.check_job:
        scripts = Path(__file__).resolve().parent
        if __package__:
            from .card import load_card
            from .geometry import run_checks
        else:
            from card import load_card
            from geometry import run_checks

        job_sha = sha(args.check_job)
        card = load_card(args.check_job)
        for key in ("breakdown", "cameras", "baseline"):
            if Path(card[key]) != getattr(args, key).resolve():
                raise ValueError(f"Geometry check job belongs to another {key}")
        checked_candidate = sha(args.candidate)
        bpy.ops.wm.open_mainfile(filepath=str(args.candidate.resolve()), use_scripts=False)
        geometry = run_checks(card, args.changed)
        if geometry["status"] != "pass":
            failures = [item for item in geometry["clearances"] + geometry["bounds"] if item["status"] == "fail"]
            raise ValueError(f"Geometry checks failed before rendering: {json.dumps(failures)}")
        if sha(args.candidate) != checked_candidate or sha(args.check_job) != job_sha:
            raise ValueError("Geometry check inputs changed during verification")
        evidence["geometry"] = {"job_sha256": job_sha, "candidate_sha256": checked_candidate,
                                "tools": {name: sha(scripts / name) for name in ("card.py", "geometry.py", "clearance.py")},
                                **geometry}

    with tempfile.TemporaryDirectory(prefix=".reference-review-", dir=args.out.parent) as temp:
        folder = Path(temp)
        reference_name = "reference" + source.suffix.lower()
        shutil.copyfile(source, folder / reference_name)
        if sha(folder / reference_name) != digest:
            raise ValueError("Reference changed while copying")
        for stage, blend in (("baseline", args.baseline), ("candidate", args.candidate)):
            scene_hash = sha(blend)
            if stage == "candidate" and checked_candidate is not None and scene_hash != checked_candidate:
                raise ValueError("Candidate changed since the geometry checks")
            bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), use_scripts=False)
            image = bpy.data.images.load(str(folder / reference_name))
            if list(image.size) != breakdown["reference"]["image_size_px"]:
                raise ValueError("Reference image dimensions differ from the breakdown")
            bpy.data.images.remove(image)
            scene = bpy.context.scene
            for key, config in settings.items():
                view = breakdown["views"][key]
                x, y, x1, y1 = view["crop_px"]
                width, height = breakdown["reference"]["image_size_px"]
                if not (0 <= x < x1 <= width and 0 <= y < y1 <= height):
                    raise ValueError(f"{key}: view crop lies outside the reference")
                record = evidence["views"].setdefault(key, {})
                if stage == "baseline":
                    record["camera"] = fit_camera(scene, view, config)
                camera = record["camera"]
                record[f"{stage}_delta_px"] = measure(scene, view, config, camera)
                path = folder / f"{key}-{stage}.png"
                render(scene, camera, path)
                record[f"{stage}_png_sha256"] = sha(path)
            if sha(blend) != scene_hash:
                raise ValueError(f"{stage} scene changed during review")
            evidence["scenes"][stage] = scene_hash
        comparison_page(folder, breakdown, evidence["views"], reference_name)
        (folder / "review.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n",
                                           encoding="utf-8")
        folder.rename(args.out)


if __name__ == "__main__":
    main()
