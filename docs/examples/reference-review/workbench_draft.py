"""CPU-only diagnostic projection of evaluated meshes; no materials or lighting."""
import time

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from contour_review import write_png

WIDTH, HEIGHT = 384, 288


def build(scene, collections):
    start = time.monotonic()
    deps = bpy.context.evaluated_depsgraph_get()
    subjects = {obj.original for obj in collections['WF Subject'].all_objects}
    context = {obj.original for obj in collections['WF Context'].all_objects} - subjects
    vertices, faces, categories = [], [], []
    instances = 0
    for instance in deps.object_instances:
        obj = instance.object
        owner = instance.parent.original if instance.is_instance and instance.parent else obj.original
        category = 1 if owner in subjects or obj.original in subjects else (2 if owner in context or obj.original in context else 0)
        if not category or obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'} or obj.hide_render:
            continue
        mesh = obj.to_mesh()
        if mesh is None:
            continue
        try:
            base = len(vertices)
            transform = instance.matrix_world
            vertices.extend(transform @ v.co for v in mesh.vertices)
            for poly in mesh.polygons:
                if len(poly.vertices) >= 3:
                    faces.append(tuple(base + v for v in poly.vertices))
                    categories.append(category)
            instances += 1
        finally:
            obj.to_mesh_clear()
    if not faces:
        raise ValueError('Draft preview has no evaluated mesh polygons')
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False)
    return tree, categories, {'instances': instances, 'vertices': len(vertices), 'polygons': len(faces),
                              'build_seconds': round(time.monotonic() - start, 3)}


def mark_edges(sketch, subjects, points, normals, world_per_pixel):
    """Outline the subject and seams where adjacent rays hit different planes."""
    for first, second in (
        ((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
        ((slice(None, -1), slice(None)), (slice(1, None), slice(None))),
    ):
        a, b = subjects[first], subjects[second]
        delta = points[second] - points[first]
        parallel = (normals[first] * normals[second]).sum(axis=2)
        off_plane = np.maximum(np.abs((delta * normals[first]).sum(axis=2)),
                               np.abs((delta * normals[second]).sum(axis=2)))
        edges = a & b & ((parallel < .94) | (off_plane > world_per_pixel * .18))
        left, right = sketch[first], sketch[second]
        left[a & ~b] = 62
        right[b & ~a] = 62
        left[edges] = np.minimum(left[edges], 102)


def render(scene, camera, tree, categories, sketch_path, silhouette_path):
    start = time.monotonic()
    frame = camera.data.view_frame(scene=scene)
    xmin, xmax = min(p.x for p in frame), max(p.x for p in frame)
    ymin, ymax = min(p.y for p in frame), max(p.y for p in frame)
    z = frame[0].z
    matrix = camera.matrix_world
    rotation = matrix.to_quaternion()
    location = matrix.translation
    sketch = np.full((HEIGHT, WIDTH), 255, dtype=np.uint8)
    subjects = np.zeros((HEIGHT, WIDTH), dtype=bool)
    points = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    normals = np.zeros_like(points)
    near, far = camera.data.clip_start, camera.data.clip_end
    is_ortho = camera.data.type == 'ORTHO'
    xs = [xmin + (index + .5) * (xmax - xmin) / WIDTH for index in range(WIDTH)]
    ys = [ymax - (index + .5) * (ymax - ymin) / HEIGHT for index in range(HEIGHT)]
    ortho_direction = rotation @ Vector((0, 0, -1))
    ortho_distance = far - near
    for y, fy in enumerate(ys):
        for x, fx in enumerate(xs):
            if is_ortho:
                origin = matrix @ Vector((fx, fy, -near))
                direction = ortho_direction
                distance = ortho_distance
            else:
                direction_local = Vector((fx, fy, z)).normalized()
                if direction_local.z >= 0:
                    continue
                near_t, far_t = near / -direction_local.z, far / -direction_local.z
                direction = rotation @ direction_local
                origin = location + direction * near_t
                distance = far_t - near_t
            hit, normal, face, _ = tree.ray_cast(origin, direction, distance)
            if face is None:
                continue
            if categories[face] == 1:
                # Tone from normals shows curvature and does not model material or illumination.
                facing = normal.dot(direction)
                sketch[y, x] = round(218 - 85 * (1 - min(1.0, abs(facing))))
                subjects[y, x] = True
                points[y, x] = hit
                normals[y, x] = -normal if facing > 0 else normal
            else:
                sketch[y, x] = 242
    world_per_pixel = max((xmax - xmin) / WIDTH, (ymax - ymin) / HEIGHT)
    if camera.data.type == 'PERSP' and subjects.any():
        mean_depth = np.median((points[subjects] - np.array(location)) @ np.array(rotation @ Vector((0, 0, -1))))
        world_per_pixel *= max(1.0, mean_depth / abs(z))
    mark_edges(sketch, subjects, points, normals, world_per_pixel)
    write_png(sketch_path, sketch)
    write_png(silhouette_path, subjects.astype(np.uint8) * 255)
    return round(time.monotonic() - start, 3)
