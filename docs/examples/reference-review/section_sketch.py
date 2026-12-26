"""Draw matching section sketches of named Blender assembly parts in two saved revisions."""
import argparse
from html import escape
import json
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from card import digest


def section_segments(mesh, obj, groups, plane):
    axis, value = plane
    mesh.calc_loop_triangles()
    coordinates = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    offsets = [point[axis] - value for point in coordinates]
    for tri in mesh.loop_triangles:
        material = mesh.materials[tri.material_index] if mesh.materials else None
        color = groups.get(material.name if material else "", groups.get(None))
        if color is None:
            continue
        edges = zip(tri.vertices, (*tri.vertices[1:], tri.vertices[0]))
        hits = {}
        for i, j in edges:
            a, b = offsets[i], offsets[j]
            if a == 0:
                hits[tuple(coordinates[i])] = coordinates[i]
            if a * b < 0:
                point = coordinates[i].lerp(coordinates[j], a / (a - b))
                hits[tuple(point)] = point
        if len(hits) == 2:
            yield color, tuple(hits.values())


def capture(scene_file, job):
    bpy.ops.wm.open_mainfile(filepath=str(scene_file), use_scripts=False)
    graph = bpy.context.evaluated_depsgraph_get()
    sections = [[] for _ in job["cuts"]]
    for obj in bpy.context.scene.objects:
        groups = {}
        for group in job["parts"]:
            if obj.get("wf_object_id") in group.get("ids", ()) or obj.name in group.get("objects", ()):
                for material in group.get("materials", (None,)):
                    groups[material] = group["color"]
        if not groups:
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            for segments, cut in zip(sections, job["cuts"]):
                axis = "xyz".index(cut["axis"])
                segments.extend(section_segments(mesh, evaluated, groups, (axis, cut["position_m"])))
        finally:
            evaluated.to_mesh_clear()
    return sections


def text(label, x, y, size=17):
    return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="#19242f">{escape(label)}</text>'


def line(a, b, color, width=1.5):
    if tuple(round(v, 2) for v in a) == tuple(round(v, 2) for v in b):
        return ""
    return f'<path d="M {a[0]:.2f} {a[1]:.2f} L {b[0]:.2f} {b[1]:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def sketch(job, pair, source_ids):
    width, row_height = 1160, 400
    height = len(job["cuts"]) * row_height + len(job["parts"]) * 24 + 82
    result = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
              f'<rect width="{width}" height="{height}" fill="#f3f5f6"/>',
              text(job["label"], 28, 36, 24), text("До", 28, 69), text("После", 598, 69)]
    for index, cut in enumerate(job["cuts"]):
        axes = tuple("xyz".index(axis) for axis in cut["screen_axes"])
        (left, right), (low, high) = cut["limits_m"]
        scale = min(520 / (right - left), 326 / (high - low))
        for column, revision in enumerate(pair):
            x, y = 28 + column * 570, 92 + index * row_height
            origin = (x, y + 31)
            result.append(text(cut["label"], x, y + 9))
            result.append(f'<svg x="{x}" y="{origin[1]}" width="520" height="326" overflow="hidden">')
            result.append('<rect width="520" height="326" fill="#ffffff"/>')
            step = cut.get("grid_m", .02) * scale
            if not math.isfinite(step) or step < 1:
                raise ValueError("Section grid must be at least one pixel apart")
            for i in range(math.floor(520 / step) + 1):
                offset = i * step
                result.append(line((offset, 0), (offset, 326), "#e8edf0", .7))
            for i in range(math.floor(326 / step) + 1):
                offset = i * step
                result.append(line((0, offset), (520, offset), "#e8edf0", .7))
            for color, points in revision[index]:
                a, b = (((p[axes[0]] - left) * scale, (high - p[axes[1]]) * scale) for p in points)
                result.append(line(a, b, color))
            result.append('</svg>')
    y = 83 + len(job["cuts"]) * row_height
    for i, group in enumerate(job["parts"]):
        y += 0 if i == 0 else 24
        result.extend((line((28, y - 5), (54, y - 5), group["color"], 3), text(group["label"], 66, y)))
    result.append(f'<metadata>{escape(json.dumps(source_ids))}</metadata></svg>')
    return "\n".join(result) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("job", "before", "after", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    job = json.loads(args.job.read_text())
    paths = (args.before, args.after)
    source_ids = {key: digest(path) for key, path in zip(("before_sha256", "after_sha256"), paths)}
    pair = [capture(path, job) for path in paths]
    if any(not cut for revision in pair for cut in revision):
        raise ValueError("A section has no selected geometry")
    with args.out.open("x", encoding="utf-8") as file:
        file.write(sketch(job, pair, source_ids))


if __name__ == "__main__":
    main()
