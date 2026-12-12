"""Resolve a Blender authoring card from an existing Definition breakdown and material family files."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


ACTIONS = {"keep", "change", "add", "remove", "unmapped"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    value = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verified_path(parent, entry):
    path = (parent / entry["path"]).resolve()
    if digest(path) != entry["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return path


def read_materials(parent, sources):
    materials = {}
    for entry in sources:
        path = verified_path(parent, entry)
        family = read(path)
        for ref, variant in family["variants"].items():
            if ref in materials:
                raise ValueError(f"Duplicate material version: {ref}")
            parameters = dict(family.get("defaults", {}))
            if variant.get("finish") is not None:
                parameters.update(family["finishes"][variant["finish"]])
            if variant.get("shade") is not None:
                parameters["base_srgb"] = family["shades"][variant["shade"]]
            parameters.update(variant.get("parameters", {}))
            materials[ref] = {"id": ref, "label": variant.get("label", ref),
                              "catalog_sha256": entry["sha256"], "parameters": parameters}
    return materials


def read_dimensions(path, breakdown_file):
    if path is None:
        return {}, {}, {}, {}, None
    data = read(path)
    if verified_path(path.parent, data["reference_breakdown"]) != breakdown_file:
        raise ValueError("Dimensions were recorded for another reference breakdown")
    return (data["parts"], read_materials(path.parent, data.get("catalogs", [])),
            data["dimension_basis"], data.get("overall_dimensions", {}), data.get("status"))


def geometry_bindings(entries, part_id):
    keys = set()
    for entry in entries:
        object_id = entry["object_id"]
        attribute = entry.get("face_attribute")
        if not isinstance(object_id, str) or not object_id.strip():
            raise ValueError(f"{part_id}: expected a stable object ID")
        if attribute is not None and (not isinstance(attribute, str) or not attribute.strip()):
            raise ValueError(f"{part_id}: invalid face attribute")
        if "expected_faces" in entry and (type(entry["expected_faces"]) is not int or entry["expected_faces"] < 1):
            raise ValueError(f"{part_id}: expected a positive face count")
        if "appearance_only" in entry and not isinstance(entry["appearance_only"], bool):
            raise ValueError(f"{part_id}: appearance_only must be Boolean")
        key = object_id, attribute
        if key in keys:
            raise ValueError(f"{part_id}: duplicate geometry binding {key}")
        keys.add(key)
    return entries


def check_profile(profile, ids):
    if set(profile) - {"clearances", "bounds_cm"}:
        raise ValueError("Unknown geometry check")
    bounds = profile.get("bounds_cm", {})
    for part, axes in bounds.items():
        if part not in ids or not axes or set(axes) - {"x", "y", "z"}:
            raise ValueError(f"{part}: expected existing part and local bounds axes x, y or z")
        for low, high in axes.values():
            if not (all(type(v) in (int, float) and isfinite(v) for v in (low, high)) and 0 <= low <= high):
                raise ValueError(f"{part}: expected a positive bounds interval in centimetres")
    seen = set()
    for pair in profile.get("clearances", ()):
        a, b = pair["parts"]
        key = frozenset((a, b))
        gap = pair["minimum_mm"]
        if len(key) != 2 or not key <= ids or key in seen:
            raise ValueError(f"Unknown, repeated or identical clearance parts: {a}, {b}")
        if type(gap) not in (int, float) or not isfinite(gap) or gap < 0:
            raise ValueError(f"{a}, {b}: expected a non-negative minimum gap in millimetres")
        seen.add(key)
    return profile


def part_row(part, measured, materials, basis, binding):
    part_id = part["id"]
    objects = binding.get("objects", [])
    action = binding.get("action", "unmapped")
    if len(set(objects)) != len(objects) or not all(isinstance(obj, str) and obj for obj in objects):
        raise ValueError(f"{part_id}: expected unique Blender object names")
    if action not in ACTIONS:
        raise ValueError(f"{part_id}: unknown review action {action}")
    if action == "add" and (objects or binding.get("geometry")):
        raise ValueError(f"{part_id}: an absent part cannot have object bindings")
    dimensions = measured.get("dimensions", {})
    if any(not unit.endswith("_cm") or isinstance(n, bool) or not isinstance(n, (int, float))
           or not isfinite(n) or n <= 0 for unit, n in dimensions.items()):
        raise ValueError(f"{part_id}: expected positive dimensions in centimetres")
    roles = {role: materials[ref] for role, ref in measured.get("material_roles", {}).items()}
    targets = binding.get("material_slots", {})
    for role, slots in targets.items():
        if role not in roles or not slots:
            raise ValueError(f"{part_id}: missing material role {role}")
        if any(slot["object"] not in objects or type(slot["slot"]) is not int or slot["slot"] < 0
               for slot in slots):
            raise ValueError(f"{part_id}: material targets must be slots of bound objects")
    return {**part, "dimensions_cm": dimensions, "dimension_source": basis.get("type", ""),
            "materials": roles, "objects": objects, "material_slots": targets, "action": action,
            "action_note": binding.get("note", ""),
            "geometry": geometry_bindings(binding.get("geometry", []), part_id)}


def read_observations(path, source_digest):
    report = read(path)
    sources = {key for key, source in report["sources"].items() if source["sha256"] == source_digest}
    if not sources:
        raise ValueError("Color observations belong to another reference")
    return {element["id"]: element for element in report["elements"] if element["source"] in sources}


def load_card(path):
    """Read a local job. Reference and material identities come from pinned Definition inputs."""
    path = Path(path).resolve()
    job = read(path)
    parent = path.parent
    breakdown_file = (parent / job["breakdown"]).resolve()
    breakdown = read(breakdown_file)
    reference = verified_path(breakdown_file.parent, breakdown["reference"])
    dimensions_file = (parent / job["dimensions"]).resolve() if job.get("dimensions") else None
    measured, materials, basis, overall, dimensions_status = read_dimensions(dimensions_file, breakdown_file)
    bindings = job.get("bindings", {})
    ids = {part["id"] for part in breakdown["parts"]}
    if len(ids) != len(breakdown["parts"]) or not ids:
        raise ValueError("Breakdown needs unique part IDs")
    unknown = (bindings.keys() | measured.keys()) - ids
    if unknown:
        raise ValueError(f"Part IDs absent from breakdown: {', '.join(sorted(unknown))}")

    cameras = (parent / job["cameras"]).resolve()
    baseline = (parent / job["baseline"]).resolve()
    if not baseline.is_file():
        raise FileNotFoundError(baseline)
    camera_ids = read(cameras).keys()
    if not camera_ids or camera_ids - breakdown["views"].keys():
        raise ValueError("Camera bindings must use views from the reference breakdown")

    parts = [part_row(part, measured.get(part["id"], {}), materials, basis, bindings.get(part["id"], {}))
             for part in breakdown["parts"]]
    if "reference_evidence" in job:
        evidence = verified_path(parent, job["reference_evidence"])
        observations = read_observations(evidence, breakdown["reference"]["sha256"])
        for part in parts:
            if part["id"] in observations:
                part["reference_observation"] = observations[part["id"]]
    return {"definition_node": breakdown["definition_node"], "label": job.get("label", breakdown.get("label", path.stem)),
            "reference_status": breakdown.get("status", "unknown"),
            "reference_path": str(reference), "reference_sha256": breakdown["reference"]["sha256"],
            "breakdown": str(breakdown_file), "cameras": str(cameras), "baseline": str(baseline),
            "dimensions_status": dimensions_status, "dimension_basis": basis, "overall_dimensions_cm": overall,
            "parts": parts, "lighting_observations": breakdown.get("lighting_observations", []),
            "action_source": str(path), "geometry_checks": check_profile(job.get("geometry_checks", {}), ids)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(load_card(args.job), ensure_ascii=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
