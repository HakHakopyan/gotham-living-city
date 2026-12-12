"""Compare authored reference outlines with visible Blender part masks."""
import argparse
from html import escape
import json
from math import hypot, isfinite
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zlib

import bpy
import numpy as np

if __package__:
    from .card import digest, load_card, read, verified_path
    from .appearance_review import load_rgb
    from .projection import visible_part_masks
    from .render import fit_camera, measure
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from card import digest, load_card, read, verified_path
    from appearance_review import load_rgb
    from projection import visible_part_masks
    from render import fit_camera, measure


def polygon_mask(polygon, crop):
    left, top, right, bottom = crop
    if len(polygon) < 3 or any(len(p) != 2 or not (left <= p[0] <= right and top <= p[1] <= bottom)
                               for p in polygon):
        raise ValueError("An outline polygon must have at least three points within its view crop")
    y, x = np.ogrid[top:bottom, left:right]
    x, y = x + .5, y + .5
    mask = np.zeros((bottom - top, right - left), dtype=bool)
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
        if ay != by:
            crosses = ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
            mask ^= crosses
    return mask


def reference_mask(spec, crop, *, mask_root=None):
    width, height = crop[2] - crop[0], crop[3] - crop[1]
    if "mask" in spec:
        if mask_root is None or {"include", "exclude"} & spec.keys():
            raise ValueError("Use either a pinned binary reference PNG or outline polygons")
        path = verified_path(mask_root, spec["mask"])
        with path.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"{path.name}: expected a PNG mask")
        pixels = load_rgb(path)
        if pixels.shape != (height, width, 3) or not np.all((pixels == 0) | (pixels == 255)):
            raise ValueError(f"{path.name}: expected a binary mask on the exact view crop")
        if not np.all(pixels[..., :1] == pixels):
            raise ValueError(f"{path.name}: expected a monochrome reference mask")
        result = pixels[..., 0] == 255
        if not result.any():
            raise ValueError(f"{path.name}: reference mask is empty")
        return result
    result = np.zeros((height, width), dtype=bool)
    for polygon in spec["include"]:
        result |= polygon_mask(polygon, crop)
    for polygon in spec.get("exclude", []):
        result &= ~polygon_mask(polygon, crop)
    if not result.any():
        raise ValueError("Reference outline is empty")
    return result


def outline_bounds(mask):
    y, x = np.nonzero(mask)
    return [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1] if x.size else None


def compare_masks(reference, candidate):
    overlap = int(np.count_nonzero(reference & candidate))
    expected = int(reference.sum())
    observed = int(candidate.sum())
    rb, cb = outline_bounds(reference), outline_bounds(candidate)
    return {"reference_only_px": expected - overlap, "model_only_px": observed - overlap, "overlap_px": overlap,
            "reference_bounds_px": rb, "model_bounds_px": cb,
            "size_delta_px": [cb[2] - cb[0] - rb[2] + rb[0], cb[3] - cb[1] - rb[3] + rb[1]] if cb else None,
            "center_delta_px": [(cb[i] + cb[i + 2] - rb[i] - rb[i + 2]) / 2 for i in range(2)] if cb else None}


def write_png(path, pixels):
    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))

    height, width = pixels.shape[:2]
    color_type = 0 if pixels.ndim == 2 else 6
    rows = b"".join(b"\x00" + row.tobytes() for row in pixels)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def write_overlay(path, reference, candidate):
    overlay = np.zeros((*reference.shape, 4), dtype=np.uint8)
    overlay[reference & candidate] = (236, 239, 249, 112)
    overlay[reference & ~candidate] = (255, 171, 82, 226)
    overlay[candidate & ~reference] = (79, 194, 255, 226)
    write_png(path, overlay)


def review_inputs(spec, card, breakdown, cameras, *, mask_root=None):
    if (spec["reference_sha256"] != card["reference_sha256"] or
            spec["definition_node"] != card["definition_node"]):
        raise ValueError("Contour spec belongs to another reference or Definition node")
    id_map = {p["id"]: p for p in card["parts"]}
    picked = {}
    for key, entry in spec["views"].items():
        if key not in cameras or key not in breakdown["views"]:
            raise ValueError(f"{key}: unknown view")
        view = breakdown["views"][key]
        left, top, right, bottom = view["crop_px"]
        w, h = breakdown["reference"]["image_size_px"]
        if not (0 <= left < right <= w and 0 <= top < bottom <= h):
            raise ValueError(f"{key}: view crop lies outside the reference")
        controls = entry["holdout_landmarks"]
        limit = entry["max_holdout_error_px"]
        if (not controls or controls.keys() & cameras[key]["landmarks"].keys() or
                controls.keys() - view["landmarks_px"].keys()):
            raise ValueError(f"{key}: holdout landmarks must be separate from camera fitting landmarks")
        if type(limit) not in (int, float) or not isfinite(limit) or limit <= 0:
            raise ValueError(f"{key}: expected a positive finite holdout error limit")
        parts = entry["parts"]
        if not parts or parts.keys() - id_map.keys():
            raise ValueError(f"{key}: contour parts must match known Definition IDs")
        if any(not id_map[p]["geometry"] for p in parts):
            raise ValueError(f"{key}: contour parts need stable geometry bindings")
        picked[key] = [id_map[p] for p in parts]
        for part in parts.values():
            reference_mask(part, view["crop_px"], mask_root=mask_root)
    if not picked:
        raise ValueError("No views selected in the contour spec")
    return picked


def align_view(scene, view, settings, plan):
    camera = fit_camera(scene, view, settings)
    residuals = measure(scene, view, {"landmarks": plan["holdout_landmarks"]}, camera)
    maximum = max(hypot(*delta) for delta in residuals.values())
    limit = plan["max_holdout_error_px"]
    return {"camera": camera, "crop_px": view["crop_px"],
            "alignment": {"status": "measurable" if maximum <= limit else "visual_only",
                          "max_error_px": maximum, "limit_px": limit, "residuals_px": residuals}}



def write_html(folder, reference_size, reference_file, report, labels):
    bx, by = reference_size
    sections = []
    for key, view in report["views"].items():
        label = {"profile": "Сбоку", "front-quarter": "В три четверти"}.get(key, key)
        left, top, right, bottom = view["crop_px"]
        width, height = right - left, bottom - top
        original = (f"width:{100 * bx / width}%;left:{-100 * left / width}%;top:{-100 * top / height}%")
        panels = []
        for part, result in view["parts"].items():
            counts = result.get("metrics")
            if counts and counts["size_delta_px"]:
                dx, dy = counts["size_delta_px"]
                cx, cy = counts["center_delta_px"]
                details = (f"Габарит по сравнению с контуром {dx:+d} px по ширине, {dy:+d} px по высоте. "
                           f"Смещение центра {cx:+g} px по горизонтали, {cy:+g} px по вертикали. "
                           f"Только рисунок {counts['reference_only_px']:,} px. Только модель {counts['model_only_px']:,} px.")
            elif counts:
                details = "Привязанная деталь целиком закрыта на проекции."
            else:
                details = "Оценка размеров скрыта. Сначала уточните ракурс."
            panels.append(f'<figure><figcaption>{escape(labels[part])}</figcaption>'
                          f'<div class="frame" style="aspect-ratio:{width}/{height}">'
                          f'<img src="{reference_file}" alt="Референс" style="{original}">'
                          f'<img class="mask" src="{result["overlay"]}" alt="Зоны совпадения и расхождения">'
                          f'</div><p>{details}</p></figure>')
        alignment = view["alignment"]
        status = "В пределах допущения для просмотра" if alignment["status"] == "measurable" else "Только визуальный просмотр"
        sections.append(f'<section><h2>{escape(label)}</h2><p>{status}. Максимальное смещение '
                        f'{alignment["max_error_px"]:.1f} px при допуске {alignment["limit_px"]:g} px.</p>'
                        f'<div class="panels">{"".join(panels)}</div></section>')
    page = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Контуры деталей</title>
<style>
*{box-sizing:border-box}body{background:#1b1d25;color:#eeedea;font:16px/1.5 system-ui,sans-serif;
max-width:1450px;margin:auto;padding:20px}a{color:#ffd39e}h2{font-size:21px}
.panels{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}
figure{margin:0;background:#252832;padding:12px}figcaption{font-weight:600;margin-bottom:6px}
.frame{position:relative;overflow:hidden}.frame img{position:absolute;display:block}.mask{inset:0;width:100%}
</style><h1>Контуры деталей</h1>
<p>Янтарный — виден на рисунке. Голубой — выступает на модели. Светлый — совмещение.
<a href="contours.json">Данные проверки</a></p>
"""
    (folder / "index.html").write_text(page + "".join(sections) + "</html>", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.out.exists():
        raise FileExistsError(args.out)
    input_shas = {"job": digest(args.job), "spec": digest(args.spec), "candidate": digest(args.candidate)}
    card = load_card(args.job)
    spec = read(args.spec)
    breakdown, cameras = read(Path(card["breakdown"])), read(Path(card["cameras"]))
    inputs = {**input_shas, "baseline": digest(Path(card["baseline"])),
              "breakdown": digest(Path(card["breakdown"])), "cameras": digest(Path(card["cameras"])),
              "reference": card["reference_sha256"]}
    picked = review_inputs(spec, card, breakdown, cameras, mask_root=args.spec.parent)
    bpy.ops.wm.open_mainfile(filepath=card["baseline"], use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    report = {"scope": "visible_surfaces_diagnostic", "definition_node": card["definition_node"],
              "inputs_sha256": inputs, "views": {}, "blender": bpy.app.version_string,
              "tools_sha256": {name: digest(Path(__file__).with_name(name))
                               for name in ("contour_review.py", "projection.py", "geometry.py", "render.py", "card.py")}}
    for key, plan in spec["views"].items():
        view = breakdown["views"][key]
        report["views"][key] = {**align_view(scene, view, cameras[key], plan), "parts": {}}

    bpy.ops.wm.open_mainfile(filepath=str(args.candidate.resolve()), use_scripts=False)
    scene = bpy.context.scene
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".contour-review-", dir=args.out.parent) as temp:
        folder = Path(temp)
        reference = Path(card["reference_path"])
        reference_file = "reference" + reference.suffix.lower()
        shutil.copyfile(reference, folder / reference_file)
        if digest(folder / reference_file) != inputs["reference"]:
            raise ValueError("Reference changed during review")
        for key, view in report["views"].items():
            masks = visible_part_masks(scene, view["camera"], picked[key])
            for index, (part, plan) in enumerate(spec["views"][key]["parts"].items()):
                reference_pixels = reference_mask(plan, view["crop_px"], mask_root=args.spec.parent)
                sent = masks[part]
                stem = f"{index}-{key}"
                path = folder / f"{stem}-overlay.png"
                write_overlay(path, reference_pixels, sent)
                saved_masks = {}
                for mask_type, mask in (("reference", reference_pixels), ("model", sent)):
                    mask_path = folder / f"{stem}-{mask_type}-mask.png"
                    write_png(mask_path, mask.astype(np.uint8) * 255)
                    saved_masks[mask_type] = {"path": mask_path.name, "sha256": digest(mask_path)}
                numbers = compare_masks(reference_pixels, sent) if view["alignment"]["status"] == "measurable" else None
                view["parts"][part] = {"overlay": path.name, "overlay_sha256": digest(path),
                                       "masks": saved_masks, "metrics": numbers}
        labels = {p["id"]: p["label"] for p in card["parts"]}
        write_html(folder, breakdown["reference"]["image_size_px"], reference_file, report, labels)
        checked = {"job": args.job, "spec": args.spec, "candidate": args.candidate,
                   **{key: Path(card[key]) for key in ("baseline", "breakdown", "cameras")}}
        if any(digest(path) != inputs[key] for key, path in checked.items()):
            raise ValueError("A review input changed before the receipt was written")
        (folder / "contours.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        folder.rename(args.out)


if __name__ == "__main__":
    main()
