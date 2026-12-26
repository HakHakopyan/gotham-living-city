"""Review a complete asset and its major groups before making localized edits."""
import argparse
from html import escape
import json
from math import hypot, isfinite
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from card import digest, load_card, read
from contour_review import align_view, compare_masks, reference_mask, review_inputs, write_overlay, write_png
from render import render
from projection import visible_part_masks
from hierarchy import groups as group_nodes, leaf_ids, load_tree, top_groups


def assessment(views, groups_by_part):
    groups = {item["group"] for view in views.values() for item in view["parts"].values()
              if item["layout_flag"]}
    top_ids = set(groups_by_part.values())
    groups.update(group for view in views.values() for group, result in view.get("groups", {}).items()
                  if group in top_ids and result["layout_flag"])
    envelope_flags = [key for key, view in views.items() if view["assembly"]["layout_flag"]]
    uncertain = [key for key, view in views.items() if view["alignment"]["status"] != "measurable"]
    if len(groups) >= 2 or envelope_flags:
        reason = "assembly_rework"
    elif uncertain:
        reason = "alignment_incomplete"
    else:
        reason = "whole_asset_review_required"
    return {"status": reason, "flagged_groups": sorted(groups), "flagged_envelopes": envelope_flags,
            "visual_only_views": uncertain}


def save_comparison(folder, key, reference, model, alignment, limit):
    overlay = folder / f"{key}-overlay.png"
    write_overlay(overlay, reference, model)
    masks = {}
    for kind, pixels in (("reference", reference), ("model", model)):
        path = folder / f"{key}-{kind}-mask.png"
        write_png(path, pixels.astype(np.uint8) * 255)
        masks[kind] = {"path": path.name, "sha256": digest(path)}
    metrics = compare_masks(reference, model) if alignment == "measurable" else None
    flag = False
    if metrics:
        size = metrics["size_delta_px"]
        center = metrics["center_delta_px"]
        flag = size is None or max(*(abs(delta) for delta in size), hypot(*center)) > limit
    return {"overlay": overlay.name, "overlay_sha256": digest(overlay), "masks": masks,
            "metrics": metrics, "layout_flag": flag}


def save_highlights(folder, key, reference, model):
    highlights = {}
    files = {}
    for kind, pixels, tint in (("reference", reference, (255, 171, 82, 86)),
                               ("model", model, (79, 194, 255, 86))):
        if pixels is None:
            continue
        path = folder / f"{key}-{kind}-highlight.png"
        layer = np.full((*pixels.shape, 4), (13, 16, 22, 118), dtype=np.uint8)
        layer[pixels] = tint
        write_png(path, layer)
        highlights[kind] = path.name
        files[kind] = digest(path)
    return {"highlights": highlights, "highlights_sha256": files}


def group_comparisons(folder, key, tree, references, models, align, limit):
    """Treat the group as the union of its annotated descendants at the current view."""
    results = {}
    for index, group in enumerate(group_nodes(tree)):
        members = leaf_ids(group)
        annotated = [part for part in members if part in references]
        mapped = [part for part in members if part in models]
        coverage = {"total_parts": len(members), "annotated_parts": len(annotated), "mapped_parts": len(mapped),
                    "missing_parts": [part for part in members if part not in references]}
        stem = f"{key}-group-{index}"
        full_model = np.logical_or.reduce([models[part] for part in mapped]) if mapped else None
        reference = None
        result = {"metrics": None, "layout_flag": False}
        if annotated:
            reference = np.logical_or.reduce([references[part] for part in annotated])
            comparable_model = np.logical_or.reduce([models[part] for part in annotated])
            status = align if len(annotated) == len(members) else "visual_only"
            result = save_comparison(folder, stem, reference, comparable_model, status, limit)
        results[group["id"]] = {**result, **save_highlights(folder, stem, reference, full_model),
                                "coverage": coverage}
    return results


def describe(item):
    stats = item["metrics"]
    if stats is None:
        return "Только визуальная проверка."
    if stats["size_delta_px"] is None:
        return "Привязанная геометрия целиком скрыта."
    w, h = stats["size_delta_px"]
    x, y = stats["center_delta_px"]
    return f"Габарит {w:+g} × {h:+g} px. Центр X {x:+g}, Y {y:+g} px."


def html(folder, report, reference_size, labels):
    rw, rh = reference_size
    ref = report["reference_file"]
    status = {"assembly_rework": "Пересмотреть компоновку объекта",
              "alignment_incomplete": "Проверить совмещение ракурсов",
              "whole_asset_review_required": "Проверить объект целиком"}
    intro = report["assessment"]
    sections = []
    for key, record in report["views"].items():
        left, top, right, bottom = record["crop_px"]
        width, height = right - left, bottom - top
        original = f"width:{100 * rw / width}%;left:{-100 * left / width}%;top:{-100 * top / height}%"
        overlay = record["assembly"]["overlay"]
        scene_frame = record["scene_frame"]["file"]
        align = record["alignment"]
        table = []
        for part, result in record["parts"].items():
            note = "Расхождение выше рабочего порога." if result["layout_flag"] else ""
            table.append(f'<tr><th>{escape(labels[part])}</th><td>{describe(result)}</td><td>{note}</td></tr>')
        label = {"profile": "Сбоку", "front-quarter": "В три четверти"}.get(key, key)
        sections.append(f'<section><h2>{escape(label)}</h2><p>Ошибка контрольных точек {align["max_error_px"]:.1f} '
                        f'px при допуске {align["limit_px"]:g} px. {describe(record["assembly"])}</p>'
                        f'<div class="row"><figure><figcaption>Референс и контур модели</figcaption>'
                        f'<div class="frame" style="aspect-ratio:{width}/{height}"><img src="{ref}" '
                        f'style="{original}" alt="Референс"><img class="mask" src="{overlay}" alt="Разница контуров"></div>'
                        f'</figure><figure><figcaption>Модель целиком</figcaption><img src="{scene_frame}" alt="Модель"></figure>'
                        f'</div><table>{"".join(table)}</table></section>')
    page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Объект целиком</title><style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:20px;background:#1a1d24;
color:#eee;font:16px/1.5 system-ui,sans-serif}a{color:#ffd39e}
section{margin:24px 0;padding:16px;background:#242833}.row{display:grid;
grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}
figure{margin:0}figure>img{width:100%;display:block}.frame{position:relative;overflow:hidden}
.frame img{position:absolute;display:block}.mask{width:100%;inset:0}
table{width:100%;border-collapse:collapse;margin:16px 0}td,th{text-align:left;padding:8px;
border-bottom:1px solid #fff3}
</style>"""
    page += (f'<h1>{escape(status[intro["status"]])}</h1>'
             '<p>Янтарный — виден на рисунке, голубой — виден на модели, светлый — совпадение. '
             '<a href="assembly.json">Данные проверки</a></p>')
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
    inputs = {"job": args.job, "spec": args.spec, "candidate": args.candidate}
    pins = {k: digest(v) for k, v in inputs.items()}
    card = load_card(args.job)
    extra = {key: Path(card[key]) for key in ("baseline", "breakdown", "cameras", "reference_path")}
    inputs.update(extra)
    pins.update({k: digest(v) for k, v in extra.items()})
    if pins["reference_path"] != card["reference_sha256"]:
        raise ValueError("Reference changed while resolving the current job")
    spec = read(args.spec)
    breakdown, cameras = read(extra["breakdown"]), read(extra["cameras"])
    labels = {part["id"]: part["label"] for part in card["parts"]}
    tree = None
    if "group_tree" in spec:
        tree_path, tree = load_tree(args.spec.parent, spec["group_tree"], card["definition_node"], labels)
        inputs["group_tree"] = tree_path
        pins["group_tree"] = spec["group_tree"]["sha256"]
    selected = review_inputs(spec, card, breakdown, cameras, mask_root=args.spec.parent)
    if len(selected) < 2:
        raise ValueError("Whole review requires two different viewpoints")
    if len({tuple(cameras[key]["direction"]) for key in selected}) < 2:
        raise ValueError("Whole review requires different camera directions")
    groups = top_groups(tree) if tree else {}
    bound_parts = [part for part in card["parts"] if part["id"] in groups and part["geometry"]]
    used_groups = set()
    for view in spec["views"].values():
        for key, plan in view["parts"].items():
            if tree:
                if key not in groups:
                    raise ValueError(f"{key}: annotated part is missing from the group tree")
                group = groups[key]
            else:
                group = plan["group"]
                if groups.setdefault(key, group) != group:
                    raise ValueError(f"{key}: the layout group changes between views")
            used_groups.add(group)
    if len(used_groups) < 2 or not all(isinstance(v, str) and v for v in used_groups):
        raise ValueError("Whole review requires major parts in at least two layout groups")
    for key, plan in spec["views"].items():
        limit = plan["layout_tolerance_px"]
        if type(limit) not in (int, float) or not isfinite(limit) or limit < plan["max_holdout_error_px"]:
            raise ValueError(f"{key}: layout tolerance must cover the alignment tolerance")
        reference_mask(plan["assembly"], breakdown["views"][key]["crop_px"], mask_root=args.spec.parent)

    bpy.ops.wm.open_mainfile(filepath=card["baseline"], use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    views = {key: align_view(scene, breakdown["views"][key], cameras[key], plan)
             for key, plan in spec["views"].items()}
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate.resolve()), use_scripts=False)
    scene = bpy.context.scene
    collection_name = spec["subject_collection"]
    collection = next((c for c in scene.collection.children_recursive if c.name == collection_name), None)
    if not collection or not any(o.type in {"MESH", "CURVE", "SURFACE", "FONT"} for o in collection.all_objects):
        raise ValueError(f"Missing visible subject geometry collection: {collection_name}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".assembly-review-", dir=args.out.parent) as temp:
        folder = Path(temp)
        reference_path = extra["reference_path"]
        target = folder / ("reference" + reference_path.suffix.lower())
        shutil.copyfile(reference_path, target)
        if digest(target) != pins["reference_path"]:
            raise ValueError("Copied reference differs from the verified image")
        for key, record in views.items():
            plan = spec["views"][key]
            masks = visible_part_masks(scene, record["camera"], bound_parts if tree else selected[key],
                                       subject_collection=collection,
                                       comparison_parts=plan["parts"] if tree else None)
            if not masks["@assembly"].any():
                raise ValueError(f"{key}: subject has no visible pixels")
            crop = record["crop_px"]
            align = record["alignment"]["status"]
            limit = plan["layout_tolerance_px"]
            expected = reference_mask(plan["assembly"], crop, mask_root=args.spec.parent)
            record["layout_tolerance_px"] = limit
            if "label" in breakdown["views"][key]:
                record["label"] = breakdown["views"][key]["label"]
            record["assembly"] = save_comparison(folder, f"{key}-assembly", expected, masks["@assembly"], align, limit)
            if tree:
                record["assembly"].update(save_highlights(folder, f"{key}-assembly", expected, masks["@assembly"]))
            references = {part: reference_mask(shape, crop, mask_root=args.spec.parent)
                          for part, shape in plan["parts"].items()}
            record["parts"] = {}
            for index, (part, reference) in enumerate(references.items()):
                stem = f"{key}-part-{index}"
                item = {"group": groups[part], **save_comparison(folder, stem, reference, masks[part], align, limit)}
                if tree:
                    item.update(save_highlights(folder, stem, reference, masks[part]))
                record["parts"][part] = item
            if tree:
                for index, part in enumerate(bound_parts):
                    part_id = part["id"]
                    if part_id not in record["parts"]:
                        record["parts"][part_id] = {
                            "group": groups[part_id], "metrics": None, "layout_flag": False,
                            "reference_missing": True,
                            **save_highlights(folder, f"{key}-unannotated-{index}", None, masks[part_id]),
                        }
                record["groups"] = group_comparisons(folder, key, tree, references, masks, align, limit)
            image = folder / f"{key}-scene.png"
            render(scene, record["camera"], image)
            record["scene_frame"] = {"file": image.name, "sha256": digest(image)}
        if any(digest(path) != pins[key] for key, path in inputs.items()):
            raise ValueError("An assembly review input changed before the receipt was written")
        report = {"scope": "whole_asset_diagnostic", "definition_node": card["definition_node"], "label": card["label"], "inputs_sha256": pins,
                  "blender": bpy.app.version_string, "reference_file": target.name, "views": views,
                  "assessment": assessment(views, groups),
                  "tools_sha256": {name: digest(Path(__file__).with_name(name))
                                   for name in ("assembly_review.py", "projection.py", "contour_review.py", "render.py")}}
        if tree:
            from group_report import write_group_report
            report["group_tree"] = tree
            report["tools_sha256"].update({name: digest(Path(__file__).with_name(name))
                                         for name in ("hierarchy.py", "group_report.py", "appearance_review.py", "markup_report.html")})
            write_group_report(folder, report, breakdown["reference"]["image_size_px"], labels)
        else:
            html(folder, report, breakdown["reference"]["image_size_px"], labels)
        (folder / "assembly.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        folder.rename(args.out)


if __name__ == "__main__":
    main()
