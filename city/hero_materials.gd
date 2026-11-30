extends RefCounted
## Canonical catalog; the GLB and runtime use the same material IDs.
const HERO_MANIFEST = "res://assets/generated/manifest.json"
const CATALOG = "res://assets/materials/catalog.json"
const LABELS: Array[String] = ["WarmWindows","CoolWindows","UnlitWindows"]
# Only the S01 asset-group mapping and capture reference live here.
# General wetness coefficients/logic are in material profiles + SurfaceState.
const SURFACES: Array[String] = ["Stone", "Metal"]
const REFERENCE_WETNESS := 0.65

static func read_catalog() -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(CATALOG))
	if not parsed is Dictionary or parsed.get("schema",0)!=1:
		push_error("Missing or invalid material catalog")
		return {}
	return parsed

static func bind(building: Node3D) -> Dictionary:
	var materials: Dictionary = {}
	var catalog: Dictionary = read_catalog()
	if catalog.is_empty():
		return materials
	# Scene radiance is specified by the asset manifest, not a catalog recolor.
	var manifest: Variant = JSON.parse_string(FileAccess.get_file_as_string(HERO_MANIFEST))
	var night_scale: float = 1.0
	if manifest is Dictionary:
		night_scale = float(manifest.get("night_window_scale",1.0))
		if night_scale < 0.0 or night_scale > 1.0 or not is_finite(night_scale):
			push_error("Invalid hero night window scale")
			return materials
	for label: String in LABELS:
		var mesh := building.find_child(label,true,false) as MeshInstance3D
		if mesh == null:
			push_error("Missing hero window group: "+label)
			continue
		var original := mesh.get_active_material(0) as StandardMaterial3D
		if original == null:
			push_error("Missing hero window material: "+label)
			continue
		var id: String = catalog["bindings"][label]
		var spec: Dictionary = catalog["materials"][id]
		var m := original.duplicate() as StandardMaterial3D
		m.albedo_color = Color(String(spec["base_color"]))
		m.roughness = float(spec["roughness"])
		m.metallic = float(spec["metallic"])
		m.emission = Color(String(spec["emission_color"]))
		var strength: float = float(spec["emission_strength"])
		m.emission_enabled = strength > 0.0
		m.set_meta("gotham_emission_strength",strength*night_scale)
		m.set_meta("gotham_material_id",id)
		mesh.material_override = m
		materials[label] = m
	return materials

static func surface_bindings() -> Dictionary:
	var catalog: Dictionary = read_catalog()
	if catalog.is_empty() or not catalog.has("bindings"):
		return {}
	var bindings: Dictionary = {}
	for label: String in SURFACES:
		if not catalog["bindings"].has(label):
			push_error("Missing facade material binding: " + label)
			return {}
		bindings[label] = String(catalog["bindings"][label])
	return bindings

static func set_daylight(materials: Dictionary, daylight: float) -> void:
	for label: String in LABELS:
		if not materials.has(label):
			continue
		var m: StandardMaterial3D = materials[label]
		m.emission_energy_multiplier = float(m.get_meta("gotham_emission_strength")) * (1.0-clampf(daylight,0.0,1.0))

static func reference_ground() -> StandardMaterial3D:
	var catalog: Dictionary = read_catalog()
	if catalog.is_empty():
		return null
	var spec: Dictionary = catalog["materials"]["asphalt_reference_01"]
	var pbr = preload("res://city/pbr_materials.gd")
	var m: StandardMaterial3D = pbr.make(String(spec["maps"]),Color(String(spec["base_color"])),Vector3(3,3,3),false)
	m.roughness = float(spec["roughness"])
	m.metallic = float(spec["metallic"])
	m.normal_scale = float(spec["normal_strength"])
	m.uv1_triplanar = false
	m.uv1_world_triplanar = false
	m.uv1_scale = Vector3(150.0/float(spec["tile_m"][0]),150.0/float(spec["tile_m"][1]),1.0)
	return m
