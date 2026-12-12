"""Resolve authored part IDs and run cheap offline checks on the evaluated Blender meshes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy

if __package__:
    from .card import digest, load_card
    from .clearance import check_clearance
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from card import digest, load_card
    from clearance import check_clearance


OBJECT_ID = "wf_object_id"


def tag_object(obj, object_id):
    """Give an authored object a persistent identifier."""
    if not isinstance(object_id, str) or not object_id.strip():
        raise ValueError(f"{obj.name}: expected a stable object ID")
    existing = obj.get(OBJECT_ID)
    if existing is not None and existing != object_id:
        raise ValueError(f"{obj.name}: object already has ID {existing}")
    obj[OBJECT_ID] = object_id


def tag_faces(mesh, name, face_indices):
    """Store an author-reviewed region on the mesh's face domain."""
    indices = set(face_indices)
    if not indices or any(type(index) is not int or not 0 <= index < len(mesh.polygons) for index in indices):
        raise ValueError(f"{mesh.name}: face selection is empty or outside the mesh")
    if mesh.attributes.get(name):
        raise ValueError(f"{mesh.name}: face attribute already exists: {name}")
    attribute = mesh.attributes.new(name=name, type="BOOLEAN", domain="FACE")
    attribute.data.foreach_set("value", [index in indices for index in range(len(mesh.polygons))])
    return len(indices)


def face_mask(mesh, name):
    if name is None:
        return None
    attribute = mesh.attributes.get(name)
    if not attribute or attribute.domain != "FACE" or attribute.data_type != "BOOLEAN":
        raise ValueError(f"{mesh.name}: expected Boolean Face attribute {name}")
    return tuple(value.value for value in attribute.data)


def index_objects(objects):
    by_id = defaultdict(list)
    for obj in objects:
        if isinstance(obj.get(OBJECT_ID), str):
            by_id[obj[OBJECT_ID]].append(obj)
    return by_id


def object_by_id(by_id, object_id):
    matches = by_id.get(object_id, ())
    if len(matches) != 1:
        raise ValueError(f"Expected one object with ID {object_id}, found {len(matches)}")
    return matches[0]


def resolve_part(part, by_id, *, allow_curves=False):
    """Resolve this part via authored IDs. Object display names are for diagnostics."""
    if not part["geometry"]:
        raise ValueError(f"{part['id']}: no geometry binding")
    resolved = []
    objects = set()
    for entry in part["geometry"]:
        object_id = entry["object_id"]
        obj = object_by_id(by_id, object_id)
        name = entry.get("face_attribute")
        if obj.type == "MESH":
            mask = face_mask(obj.data, name)
            count = len(obj.data.polygons) if mask is None else sum(mask)
            if not count or ("expected_faces" in entry and entry["expected_faces"] != count):
                raise ValueError(f"{part['id']}: {object_id} face selection changed ({count} faces)")
        elif allow_curves and obj.type in {"CURVE", "SURFACE", "FONT"} and not name and "expected_faces" not in entry:
            count = None
        else:
            raise ValueError(f"{part['id']}: {object_id} must be a mesh for this binding")
        if (object_id, None) in objects or name is None and any(key == object_id for key, _ in objects):
            raise ValueError(f"{part['id']}: overlapping whole-object and face bindings for {object_id}")
        objects.add((object_id, name))
        resolved.append((obj, object_id, name, count))
    return resolved


def extract_surface(part, by_id, depsgraph):
    triangles = []
    sources = []
    physical = [entry for entry in part["geometry"] if not entry.get("appearance_only")]
    for obj, object_id, attribute, base_count in resolve_part({**part, "geometry": physical}, by_id):
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
        if mesh is None:
            raise ValueError(f"{part['id']}: evaluated mesh is missing for {object_id}")
        try:
            mask = face_mask(mesh, attribute)
            mesh.calc_loop_triangles()
            points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
            start = len(triangles)
            triangles.extend(tuple(points[i] for i in tri.vertices) for tri in mesh.loop_triangles
                             if mask is None or mask[tri.polygon_index])
            if len(triangles) == start:
                raise ValueError(f"{part['id']}: no evaluated surface for {object_id}")
            sources.append({"object_id": object_id, "object_name": obj.name, "face_attribute": attribute,
                            "base_faces": base_count, "triangles": len(triangles) - start})
        finally:
            evaluated.to_mesh_clear()
    return triangles, sources


def bounds_cm(triangles):
    low = [float("inf")] * 3
    high = [-float("inf")] * 3
    for triangle in triangles:
        for point in triangle:
            for axis, value in enumerate(point):
                low[axis] = min(low[axis], value)
                high[axis] = max(high[axis], value)
    return {axis: (high[i] - low[i]) * 100 for i, axis in enumerate("xyz")}


def run_checks(card, changed=()):
    """Check all declared constraints, or only those involving the changed parts."""
    all_parts = {part["id"]: part for part in card["parts"]}
    follow = set(changed)
    if follow - all_parts.keys():
        raise ValueError(f"Unknown changed parts: {', '.join(sorted(follow - all_parts.keys()))}")
    profile = card["geometry_checks"]
    pairs = [check for check in profile.get("clearances", ()) if not follow or follow.intersection(check["parts"])]
    bounds = {key: limits for key, limits in profile.get("bounds_cm", {}).items() if not follow or key in follow}
    if not pairs and not bounds:
        raise ValueError("No checks configured for the selected parts")

    needed = set(bounds).union(part for check in pairs for part in check["parts"])
    by_id = index_objects(bpy.context.scene.objects)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    triangles = {}
    evidence = {}
    for key in sorted(needed):
        triangles[key], sources = extract_surface(all_parts[key], by_id, depsgraph)
        evidence[key] = {"geometry": sources, "world_bounds_cm": bounds_cm(triangles[key])}

    gap_results = []
    for check in pairs:
        a, b = check["parts"]
        result = check_clearance(triangles[a], triangles[b], check["minimum_mm"])
        gap_results.append({**check, **result})
    bound_checks = []
    for part, limits in bounds.items():
        sizes = evidence[part]["world_bounds_cm"]
        passed = all(low <= sizes[axis] <= high for axis, (low, high) in limits.items())
        bound_checks.append({"part": part, "limits_cm": limits, "status": "pass" if passed else "fail"})

    passed = all(x["status"] == "pass" for x in gap_results + bound_checks)
    return {"scope": "evaluated_surfaces_current_pose", "frame": bpy.context.scene.frame_current,
            "definition_node": card["definition_node"], "changed_parts": sorted(follow),
            "status": "pass" if passed else "fail", "parts": evidence,
            "clearances": gap_results, "bounds": bound_checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--changed", action="append", default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.data.filepath or bpy.data.is_dirty and not bpy.app.background:
        raise ValueError("Open the saved scene revision to verify")
    source = Path(bpy.data.filepath)
    identity = digest(source)
    job_hash = digest(args.job)
    result = run_checks(load_card(args.job), args.changed)
    if digest(source) != identity or digest(args.job) != job_hash:
        raise ValueError("The scene or job changed during verification")
    result.update(scene_sha256=identity, job_sha256=job_hash, blender=bpy.app.version_string)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print(f"Geometry {result['status']}: {args.out}")
    if result["status"] != "pass":
        raise RuntimeError(f"Geometry checks failed. See {args.out}")


if __name__ == "__main__":
    main()
