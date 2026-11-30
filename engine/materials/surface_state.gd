extends RefCounted
## Reusable per-object PBR material-state adapter (S01, ADR-0009).
## Bind an explicit mesh-name -> catalog material-ID map. No object-type assumptions.
## Lighting, geometry, material provenance and shared source texture maps are unchanged.
const PROFILE_PATH := "res://assets/materials/surface_profiles.json"

static func _fraction(value: Variant) -> bool:
	if typeof(value) != TYPE_INT and typeof(value) != TYPE_FLOAT:
		return false
	var n: float = float(value)
	return is_finite(n) and n >= 0.0 and n <= 1.0

static func read_profiles() -> Dictionary:
	if not FileAccess.file_exists(PROFILE_PATH):
		push_error("Missing surface-response profiles")
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PROFILE_PATH))
	if not parsed is Dictionary or parsed.get("schema", 0) != 1 or not parsed.get("profiles") is Dictionary:
		push_error("Invalid surface-response profile schema")
		return {}
	return parsed

static func bind(object_root: Node3D, bindings: Dictionary) -> Dictionary:
	# Validate all entries before changing any mesh. Each key is an exact unique
	# MeshInstance3D name; values are stable material IDs from the catalog.
	var bound: Dictionary = {}
	if object_root == null or bindings.is_empty():
		return bound
	var doc: Dictionary = read_profiles()
	if doc.is_empty():
		return bound
	var profiles: Dictionary = doc["profiles"]
	var staged: Dictionary = {}
	for raw_name: Variant in bindings:
		var mesh_name: String = String(raw_name)
		var material_id: String = String(bindings[raw_name])
		if mesh_name.is_empty() or mesh_name.contains("*") or mesh_name.contains("?") or not profiles.has(material_id):
			push_error("Unknown material ID or invalid surface name: " + mesh_name + "/" + material_id)
			return {}
		var profile: Variant = profiles[material_id]
		if not profile is Dictionary or not _fraction(profile.get("wet_albedo_factor")) or not _fraction(profile.get("wet_roughness")) or not _fraction(profile.get("wet_normal_factor")):
			push_error("Invalid response coefficients: " + material_id)
			return {}
		var matches: Array[Node] = object_root.find_children(mesh_name, "MeshInstance3D", true, false)
		if matches.size() != 1:
			push_error("Expected exactly one mesh named: " + mesh_name)
			return {}
		var mesh := matches[0] as MeshInstance3D
		if mesh.mesh == null or mesh.mesh.get_surface_count() != 1:
			push_error("Surface response requires one-surface mesh: " + mesh_name)
			return {}
		var original := mesh.get_active_material(0) as StandardMaterial3D
		if original == null:
			push_error("Expected StandardMaterial3D on: " + mesh_name)
			return {}
		staged[mesh_name] = {"mesh": mesh, "original": original, "id": material_id, "profile": profile}
	for mesh_name: String in staged:
		var entry: Dictionary = staged[mesh_name]
		var material := (entry["original"] as StandardMaterial3D).duplicate() as StandardMaterial3D
		material.set_meta("gotham_material_id", entry["id"])
		material.set_meta("gotham_dry_albedo", material.albedo_color)
		material.set_meta("gotham_dry_roughness", material.roughness)
		material.set_meta("gotham_dry_normal", material.normal_scale)
		material.set_meta("gotham_wet_profile", (entry["profile"] as Dictionary).duplicate(true))
		(entry["mesh"] as MeshInstance3D).material_override = material
		bound[mesh_name] = material
	set_wetness(bound, 0.0)
	return bound

static func set_wetness(bound: Dictionary, wetness: float) -> void:
	if not is_finite(wetness):
		push_error("Non-finite material wetness")
		return
	var amount: float = clampf(wetness, 0.0, 1.0)
	for name: Variant in bound:
		var material: StandardMaterial3D = bound[name] as StandardMaterial3D
		if material == null or not material.has_meta("gotham_wet_profile"):
			continue
		var profile: Dictionary = material.get_meta("gotham_wet_profile")
		var base: Color = material.get_meta("gotham_dry_albedo")
		var albedo_factor: float = lerpf(1.0, float(profile["wet_albedo_factor"]), amount)
		material.albedo_color = Color(base.r * albedo_factor, base.g * albedo_factor, base.b * albedo_factor, base.a)
		material.roughness = lerpf(float(material.get_meta("gotham_dry_roughness")), float(profile["wet_roughness"]), amount)
		material.normal_scale = float(material.get_meta("gotham_dry_normal")) * lerpf(1.0, float(profile["wet_normal_factor"]), amount)
		# Never alter material.metallic, textures, UVs, lights or geometry.
