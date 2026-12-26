"""Check one changed Definition part and generate geometry and appearance evidence."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil
import sys
import tempfile
from time import perf_counter

import bpy
import numpy as np
from mathutils import Vector

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from appearance_review import compare_appearance, compare_three, load_rgb
from card import digest, load_card, read
from contour_review import align_view, compare_masks, reference_mask, review_inputs, write_overlay, write_png
from geometry import run_checks
from projection import visible_part_masks
from render import render


NEUTRAL_RIG = (
    ("Key", (4, -3, 6), 2.0),
    ("Fill", (3, 4, 2), 0.65),
)


def neutral_light(scene):
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    world = bpy.data.worlds.new("Review neutral")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.18, .18, .18, 1)
    background.inputs["Strength"].default_value = .35
    scene.world = world
    for name, direction, energy in NEUTRAL_RIG:
        light = bpy.data.lights.new(f"Review neutral {name}", "SUN")
        light.energy = energy
        light.color = (1, 1, 1)
        light.angle = .18
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.render.dither_intensity = 0
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1



def scene_light_snapshot(scene):
    """Record comparable scene controls; not a proof of identical illumination."""
    def value(v):
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        try:
            return [value(x) for x in v]
        except TypeError:
            return str(v)

    def nodes(tree):
        if not tree:
            return None
        return {"nodes": [{"name": n.name, "type": n.bl_idname,
                           "inputs": {i.name: value(i.default_value) for i in n.inputs
                                      if hasattr(i, "default_value")}}
                          for n in sorted(tree.nodes, key=lambda n: n.name)],
                "links": sorted([[l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name]
                                 for l in tree.links])}
    world = scene.world
    lights = []
    for obj in sorted((o for o in scene.objects if o.type == "LIGHT"), key=lambda o: o.name):
        light = obj.data
        lights.append({"name": obj.name, "data": light.name, "type": light.type,
                       "hide_render": obj.hide_render, "matrix_world": value(obj.matrix_world),
                       "energy": light.energy, "color": value(light.color),
                       "use_nodes": light.use_nodes, "nodes": nodes(light.node_tree) if light.use_nodes else None,
                       "size": getattr(light, "size", None), "angle": getattr(light, "angle", None),
                       "spot_size": getattr(light, "spot_size", None),
                       "spot_blend": getattr(light, "spot_blend", None)})
    return {"renderer": scene.render.engine, "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look, "exposure": scene.view_settings.exposure,
            "gamma": scene.view_settings.gamma, "world": None if world is None else
            {"name": world.name, "color": value(world.color), "use_nodes": world.use_nodes,
             "nodes": nodes(world.node_tree) if world.use_nodes else None}, "lights": lights}


def changed_fields(before, after, path=""):
    if isinstance(before, dict) and isinstance(after, dict):
        return [field for key in sorted(before.keys() | after.keys())
                for field in changed_fields(before.get(key), after.get(key), f"{path}.{key}" if path else key)]
    return [] if before == after else [path]

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def file_evidence(path):
    return {"path": path.name, "sha256": digest(path)}


def render_pass(scene, records, folder, kind):
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    for view, record in records.items():
        path = folder / f"{view}-{kind}.png"
        render(scene, record["camera"], path)
        record["images"][kind] = file_evidence(path)


def mask_evidence(folder, view, kind, mask):
    path = folder / f"{view}-{kind}-mask.png"
    write_png(path, mask.astype(np.uint8) * 255)
    return file_evidence(path)


def model_evidence(scene, folder, records, part, stage):
    masks = {}
    for view, record in records.items():
        mask = visible_part_masks(scene, record["camera"], [part])[part["id"]]
        masks[view] = mask
        record["masks"][stage] = mask_evidence(folder, view, stage, mask)
    return masks


def summarize_view(folder, view, record, reference_pixels, reference, before, after, scene_lights_match):
    record["masks"]["reference"] = mask_evidence(folder, view, "reference", reference)
    for stage, mask in (("before", before), ("after", after)):
        path = folder / f"{view}-{stage}-outline.png"
        write_overlay(path, reference, mask)
        record["outlines"][stage] = file_evidence(path)
    if record["alignment"]["status"] == "measurable":
        record["shape"] = {"before": compare_masks(reference, before), "after": compare_masks(reference, after)}
        if scene_lights_match:
            rendered_before = load_rgb(folder / record["images"]["scene_before"]["path"])
            rendered_after = load_rgb(folder / record["images"]["scene_after"]["path"])
            record["reference_appearance"] = compare_three(reference_pixels, rendered_before, rendered_after,
                                                              reference, before, after)
        else:
            record["reference_appearance"] = {"status": "lighting_mismatch"}
    else:
        record["shape"] = None
        record["reference_appearance"] = {"status": "visual_only"}

    neutral_before = load_rgb(folder / record["images"]["neutral_before"]["path"])
    neutral_after = load_rgb(folder / record["images"]["neutral_after"]["path"])
    record["neutral_appearance"] = compare_appearance(neutral_before, neutral_after, before, after)


def palette_html(palette):
    def chips(colors):
        return " ".join(f'<span><i style="background:{color}"></i>{color}</span>' if color else "<span>·</span>"
                        for color in colors)

    return (chips([palette[k] for k in ("shadow", "mid", "highlight")])
            + f'<div class="bands">{chips(palette["bands"])}</div>')


def appearance_html(title, labels, item):
    status = item["status"]
    if status == "visual_only":
        return f"<h3>{title}</h3><p>Числа скрыты. Контрольная точка вышла за допуск.</p>"
    count = item["support_pixels"]
    coverage = item["support_coverage"]
    support = f"Общая внутренняя область &nbsp; {count} px · {coverage:.0%} меньшей маски"
    if status == "insufficient_support":
        return f"<h3>{title}</h3><p>{support}. Для палитры мало сопоставимых пикселей.</p>"
    rows = (f"<div>{label} &nbsp; {palette_html(item[key])}</div>"
            for label, key in zip(labels, ("reference", "candidate")))
    return f"<h3>{title}</h3><p>{support}</p>" + "".join(rows)



def triple_appearance_html(item):
    if item["status"] == "lighting_mismatch":
        return "<h3>Рисунок и свет сцены</h3><p>Числа скрыты. Настройки света различались.</p>"
    if item["status"] == "visual_only":
        return "<h3>Рисунок и свет сцены</h3><p>Числа скрыты. Контрольная точка вышла за допуск.</p>"
    support = f'Общая внутренняя область трёх масок {item["support_pixels"]} px · {item["support_coverage"]:.0%} меньшей маски.'
    if item["status"] == "insufficient_support":
        return f"<h3>Рисунок и свет сцены</h3><p>{support} Для сравнения мало пикселей.</p>"
    d = item["median_cie76"]
    direction = {"closer": "ближе", "farther": "дальше", "unchanged": "без изменения"}[item["direction"]]
    rows = "".join(f'<div>{label} &nbsp; {palette_html(item[key])}</div>'
                   for label, key in (("Рисунок", "reference"), ("До", "before"), ("После", "after")))
    return (f'<h3>Рисунок и свет сцены</h3><p>{support} Медиана попиксельной CIE76 до цвета рисунка. '
            f'до {d["before"]:.2f}, после {d["after"]:.2f}. Результат после правки {direction}. '
            f'Числа помогают сравнить цвет. Художественный результат оценивают по кадрам.</p>{rows}')

def contour_frame(record, folder_ref, ref_size, stage):
    left, top, right, bottom = record["crop_px"]
    width, height = right - left, bottom - top
    rw, rh = ref_size
    original = f"width:{100 * rw / width}%;left:{-100 * left / width}%;top:{-100 * top / height}%"
    label = "До правки" if stage == "before" else "После правки"
    img = record["outlines"][stage]["path"]
    return (f'<figure><figcaption>{label}</figcaption><div class="frame" style="aspect-ratio:{width}/{height}">'
            f'<img src="{folder_ref}" style="{original}" alt="Референс">'
            f'<img class="overlay" src="{img}" alt="Разница контуров"></div></figure>')


def write_html(folder, report, ref_size):
    page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Проверка детали</title><style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:20px;background:#1a1d24;
color:#eee;font:16px/1.5 system-ui,sans-serif}a{color:#ffd39e}
section{margin:24px 0;padding:16px;background:#242833}.row{display:grid;
grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}
figure{margin:0}figure>img{width:100%;display:block}.frame{position:relative;overflow:hidden}
.frame img{position:absolute;display:block}.overlay{width:100%;inset:0}
i{display:inline-block;width:16px;height:16px;border:1px solid #fff5;margin-right:4px;vertical-align:middle}
span{display:inline-block;white-space:nowrap;margin-right:8px}.bands{margin:4px 0 12px}
</style>"""
    sections = []
    for key, record in report["views"].items():
        alignment = record["alignment"]
        label = {"profile": "Сбоку", "front-quarter": "В три четверти"}.get(key, key)
        shapes = []
        for stage, caption in (("before", "До"), ("after", "После")):
            if record["shape"] and (m := record["shape"][stage])["size_delta_px"]:
                w, h = m["size_delta_px"]
                x, y = m["center_delta_px"]
                shapes.append(f"{caption}. Ширина {w:+g}, высота {h:+g}, центр X {x:+g} и Y {y:+g} px относительно рисунка.")
        contours = "".join(contour_frame(record, report["reference_file"]["path"], ref_size, stage)
                           for stage in ("before", "after"))
        frames = "".join(f'<figure><figcaption>{caption}</figcaption><img src="{record["images"][kind]["path"]}" alt="{caption}"></figure>'
                         for kind, caption in (("scene_before", "Свет сцены · до"),
                                               ("scene_after", "Свет сцены · после"),
                                               ("neutral_before", "Нейтральный свет · до"),
                                               ("neutral_after", "Нейтральный свет · после")))
        colors = (triple_appearance_html(record["reference_appearance"])
                  + appearance_html("Нейтральный свет", ("До", "После"), record["neutral_appearance"]))
        sections.append(f'<section><h2>{escape(label)}</h2><p>Контроль ракурса {alignment["max_error_px"]:.1f} '
                        f'px при допуске {alignment["limit_px"]:g} px.</p><p>{" ".join(shapes)}</p>'
                        f'<div class="row">{contours}</div><div class="row">{frames}</div>{colors}</section>')
    light_note = ('Зафиксированные настройки света совпадают.' if report['scene_light']['controls_match'] else
                  'Различаются настройки света. ' + escape(', '.join(report['scene_light']['changed_fields'])))
    page += f'<p>{light_note} Проверка охватывает записанные настройки. На кадр также влияют геометрия, материалы и отражённый свет.</p>'
    whole = report["assembly_context"]
    if whole["status"] == "assembly_rework":
        note = "Общий отчёт требует переработки компоновки. Эта проверка касается одной детали."
    elif whole["coverage"] == "baseline":
        note = "Общая проверка относится к исходной версии. Здесь проверена изменённая деталь."
    elif whole["coverage"] == "exact_candidate":
        note = "Отчёт по детали дополняет отдельную проверку объекта целиком."
    else:
        note = "Локальная диагностика. Оценка объекта целиком отсутствует."
    page += (f'<h1>{escape(report["part_label"])}</h1><p>{note} <a href="review.json">Данные проверки</a></p>'
             '<p>Янтарный — рисунок, голубой — модель, светлый — совпадение. Палитры показывают тени, полутона, '
             'светлые области и семь полос сверху вниз.</p>')
    (folder / "index.html").write_text(page + "".join(sections) + "</html>", encoding="utf-8")


def assembly_context(path, card, pins):
    if path is None:
        return {"status": "missing", "coverage": "part_only"}
    whole = read(path)
    if (whole.get("scope") != "whole_asset_diagnostic" or
            whole["definition_node"] != card["definition_node"] or
            whole["inputs_sha256"]["reference_path"] != pins["reference_path"]):
        raise ValueError("Whole review belongs to another object or reference")
    for key in ("breakdown", "cameras"):
        if whole["inputs_sha256"][key] != pins[key]:
            raise ValueError(f"Whole review is stale for the current {key}")
    candidate = whole["inputs_sha256"]["candidate"]
    if candidate == pins["candidate"]:
        coverage = "exact_candidate"
    elif candidate == pins["baseline"]:
        coverage = "baseline"
    else:
        raise ValueError("Whole review is stale for this baseline and candidate")
    return {"status": whole["assessment"]["status"], "coverage": coverage,
            "report_sha256": pins["assembly_report"], "flagged_groups": whole["assessment"]["flagged_groups"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--part", required=True, help="Part ID from the Definition")
    parser.add_argument("--view", action="append", default=[], help="Limit review to specified outline views")
    parser.add_argument("--assembly-report", type=Path, help="Record a matching whole-object review")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    started = perf_counter()
    if args.out.exists():
        raise FileExistsError(args.out)
    inputs = {"job": args.job, "spec": args.spec, "candidate": args.candidate}
    if args.assembly_report:
        inputs["assembly_report"] = args.assembly_report
    pins = {key: digest(path) for key, path in inputs.items()}
    card = load_card(args.job)
    extra = {key: Path(card[key]) for key in ("baseline", "breakdown", "cameras", "reference_path")}
    inputs.update(extra)
    pins.update({key: digest(path) for key, path in extra.items()})
    if pins["reference_path"] != card["reference_sha256"]:
        raise ValueError("Reference changed during review setup")
    spec = read(args.spec)
    breakdown, cameras = read(inputs["breakdown"]), read(inputs["cameras"])
    selected_views = {key: {**plan, "parts": {args.part: plan["parts"][args.part]}}
                      for key, plan in spec["views"].items() if args.part in plan["parts"]}
    if args.view:
        unknown = set(args.view) - selected_views.keys()
        if unknown:
            raise ValueError(f"{args.part}: views without authored outlines: {', '.join(sorted(unknown))}")
        selected_views = {key: plan for key, plan in selected_views.items() if key in args.view}
    if not selected_views:
        raise ValueError(f"{args.part}: no authored contour views")
    picked = review_inputs({**spec, "views": selected_views}, card, breakdown, cameras, mask_root=args.spec.parent)
    part = next(iter(picked.values()))[0]
    context = assembly_context(args.assembly_report, card, pins)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    geometry_started = perf_counter()
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate.resolve()), use_scripts=False)
    geometry = run_checks(card, [args.part])
    geometry_time = perf_counter() - geometry_started
    if geometry["status"] != "pass":
        args.out.mkdir()
        write_json(args.out / "geometry-failed.json", {"inputs_sha256": pins, **geometry})
        raise ValueError(f"Geometry checks failed. See {args.out / 'geometry-failed.json'}")

    timings = {"geometry": geometry_time}
    light = {"mode": "fixed_achromatic_rig", "renderer": "BLENDER_EEVEE_NEXT", "samples": 64,
             "dither": 0, "view_transform": "AgX", "look": "None", "exposure": 0, "gamma": 1,
             "sun": NEUTRAL_RIG, "sun_angle_rad": .18, "world_color_linear": [.18, .18, .18], "world_strength": .35}
    report = {"scope": "local_part_diagnostic", "definition_node": card["definition_node"], "part": args.part,
              "part_label": part["label"], "inputs_sha256": pins, "blender": bpy.app.version_string,
              "geometry": geometry, "neutral_light": light, "views": {}, "assembly_context": context,
              "appearance_support": {"min_pixels": 64, "min_coverage_of_smaller_mask": .20}}
    repo = Path(__file__).resolve().parent
    report["tools_sha256"] = {name: digest(repo / name) for name in
                              ("part_review.py", "appearance_review.py", "contour_review.py", "projection.py",
                               "render.py", "geometry.py", "clearance.py", "card.py")}
    with tempfile.TemporaryDirectory(prefix=".part-review-", dir=args.out.parent) as temp:
        folder = Path(temp)
        refer = inputs["reference_path"]
        reference = folder / ("reference" + refer.suffix.lower())
        shutil.copyfile(refer, reference)
        report["reference_file"] = file_evidence(reference)
        if report["reference_file"]["sha256"] != pins["reference_path"]:
            raise ValueError("Copied reference differs from the verified source")
        timings["prepare_inputs"] = perf_counter() - started - geometry_time

        phase = perf_counter()
        bpy.ops.wm.open_mainfile(filepath=card["baseline"], use_scripts=False)
        scene = bpy.context.scene
        bpy.context.view_layer.update()
        for key, plan in selected_views.items():
            alignment = align_view(scene, breakdown["views"][key], cameras[key], plan)
            report["views"][key] = {**alignment, "masks": {}, "images": {}, "outlines": {}}
        records = report["views"]
        before = model_evidence(scene, folder, records, part, "before")
        scene_before = scene_light_snapshot(scene)
        render_pass(scene, records, folder, "scene_before")
        neutral_light(scene)
        render_pass(scene, records, folder, "neutral_before")
        timings["before_masks_and_frames"] = perf_counter() - phase

        phase = perf_counter()
        bpy.ops.wm.open_mainfile(filepath=str(args.candidate.resolve()), use_scripts=False)
        scene = bpy.context.scene
        after = model_evidence(scene, folder, records, part, "after")
        scene_after = scene_light_snapshot(scene)
        differences = changed_fields(scene_before, scene_after)
        report["scene_light"] = {"before": scene_before, "after": scene_after,
                                 "changed_fields": differences,
                                 "controls_match": not differences,
                                 "limitations": "Recorded controls and node inputs/links only; node properties, textures, collection visibility, indirect lighting, geometry and material changes can affect illumination."}
        render_pass(scene, records, folder, "scene_after")
        neutral_light(scene)
        render_pass(scene, records, folder, "neutral_after")
        timings["after_masks_and_frames"] = perf_counter() - phase

        phase = perf_counter()
        reference_rgb = load_rgb(reference)
        ref_size = breakdown["reference"]["image_size_px"]
        if list(reference_rgb.shape[:2][::-1]) != ref_size:
            raise ValueError("Reference image dimensions differ from the breakdown")
        for key, record in records.items():
            crop = record["crop_px"]
            x, y, x1, y1 = crop
            expected = reference_mask(selected_views[key]["parts"][args.part], crop, mask_root=args.spec.parent)
            summarize_view(folder, key, record, reference_rgb[y:y1, x:x1], expected, before[key], after[key],
                           report["scene_light"]["controls_match"])
        write_html(folder, report, ref_size)
        if any(digest(path) != pins[key] for key, path in inputs.items()):
            raise ValueError("A part review input changed before the receipt was written")
        timings["analysis_and_report"] = perf_counter() - phase
        timings["total"] = perf_counter() - started
        report["seconds"] = {key: round(value, 3) for key, value in timings.items()}
        write_json(folder / "review.json", report)
        folder.rename(args.out)


if __name__ == "__main__":
    main()
