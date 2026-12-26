"""Rasterize visible evaluated surfaces into fitted orthographic pixel masks.

Opaque, double-sided mesh surfaces (including evaluated curves) occlude each other.
Materials, transparency, volumes, render clipping, motion blur and instances are
not modeled. Part bindings follow geometry.resolve_part. Only meshes support face regions.
Coincident surfaces are assigned to the first encountered object/triangle.
"""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

if __package__:
    from .geometry import face_mask, index_objects, resolve_part
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from geometry import face_mask, index_objects, resolve_part


def visible_part_masks(scene, camera, selected_parts, *, subject_collection=None, comparison_parts=None):
    """Return visible masks. Only parts used for contour comparison need exclusive faces."""
    width, height = map(int, camera["size_px"])
    if width <= 0 or height <= 0 or list(camera["size_px"]) != [width, height]:
        raise ValueError("Camera size must contain positive integer pixels")
    direction = Vector(camera["direction"])
    if not direction.length:
        raise ValueError("Camera direction is zero")
    direction.normalize()
    right = Vector((0, 0, 1)).cross(direction)
    if not right.length:
        raise ValueError("Camera direction must have a horizontal component")
    right.normalize()
    up = direction.cross(right)
    scale = float(camera["pixels_per_meter"])
    if scale <= 0:
        raise ValueError("Camera scale must be positive")
    offset = camera["pixel_offset"]
    ids = [part["id"] for part in selected_parts]
    if len(set(ids)) != len(ids) or "@assembly" in ids:
        raise ValueError("Duplicate or reserved part ID")
    by_id = index_objects(scene.objects)
    strict_parts = set(ids) if comparison_parts is None else set(comparison_parts)
    if strict_parts.difference(ids):
        raise ValueError("Comparison parts must be selected for projection")
    strict_numbers = {number for number, part_id in enumerate(ids) if part_id in strict_parts}
    # Single owners keep their part number. Shared visual bindings get one extra
    # label per combination, so depth tests still write one integer per pixel.
    labels_by_part = [[number] for number in range(len(ids))]
    shared_labels = {}
    bindings = {}
    for number, part in enumerate(selected_parts):
        for obj, _, attribute, _ in resolve_part(part, by_id, allow_curves=True):
            bindings.setdefault(obj, []).append((number, attribute))

    if scene != bpy.context.scene:
        raise ValueError("Scene must be the current Blender context scene")
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depth = np.full((height, width), -np.inf)
    owner = np.full((height, width), -1, dtype=np.int32)
    # An object is renderable when at least one collection path is render-enabled.
    renderable = set()
    def collect(collection):
        if collection.hide_render:
            return
        renderable.update(collection.objects)
        for child in collection.children:
            collect(child)
    collect(scene.collection)
    subject = set(subject_collection.all_objects) if subject_collection is not None else set()
    subject_pixels = np.zeros((height, width), dtype=bool) if subject_collection is not None else None
    # Iterate the active view layer; excluded objects are not rendered either.
    for obj in bpy.context.view_layer.objects:
        if obj not in renderable or obj.hide_render or obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'}:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
        if mesh is None:
            continue
        try:
            mesh.calc_loop_triangles()
            masks = [(number, face_mask(mesh, attr)) for number, attr in bindings.get(obj, ())]
            vertices = np.empty((len(mesh.vertices), 3), dtype=np.float64)
            for i, vertex in enumerate(mesh.vertices):
                point = evaluated.matrix_world @ vertex.co
                vertices[i] = (point.dot(right) * scale + offset[0],
                               -point.dot(up) * scale + offset[1], point.dot(direction))
            for triangle in mesh.loop_triangles:
                points = vertices[list(triangle.vertices)]
                x0 = max(0, int(np.ceil(points[:, 0].min() - .5)))
                x1 = min(width, int(np.floor(points[:, 0].max() - .5)) + 1)
                y0 = max(0, int(np.ceil(points[:, 1].min() - .5)))
                y1 = min(height, int(np.floor(points[:, 1].max() - .5)) + 1)
                if x0 >= x1 or y0 >= y1:
                    continue
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = points
                denominator = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(denominator) < 1e-12:
                    continue
                x = np.arange(x0, x1)[None, :] + .5
                y = np.arange(y0, y1)[:, None] + .5
                a = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / denominator
                b = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / denominator
                c = 1 - a - b
                z = a * az + b * bz + c * cz
                target_depth = depth[y0:y1, x0:x1]
                hit = (a >= -1e-10) & (b >= -1e-10) & (c >= -1e-10) & (z > target_depth)
                if not hit.any():
                    continue
                target_depth[hit] = z[hit]
                matched = tuple(number for number, mask in masks
                                if mask is None or mask[triangle.polygon_index])
                if len(matched) < 2:
                    label = matched[0] if matched else -1
                else:
                    if sum(number in strict_numbers for number in matched) > 1:
                        raise ValueError("Overlapping part bindings on an evaluated face")
                    owners = tuple(dict.fromkeys(matched))
                    label = shared_labels.get(owners)
                    if label is None:
                        label = shared_labels[owners] = len(ids) + len(shared_labels)
                        for number in owners:
                            labels_by_part[number].append(label)
                owner[y0:y1, x0:x1][hit] = label
                if subject_pixels is not None:
                    subject_pixels[y0:y1, x0:x1][hit] = obj in subject
        finally:
            evaluated.to_mesh_clear()
    result = {part_id: owner == labels[0] if len(labels) == 1 else np.isin(owner, labels)
              for part_id, labels in zip(ids, labels_by_part)}
    if subject_pixels is not None:
        result["@assembly"] = subject_pixels
    return result
