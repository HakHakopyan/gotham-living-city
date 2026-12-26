extends RefCounted
## Canonical catalog; the GLB and runtime use the same material IDs.
const CATALOG = "res://assets/materials/catalog.json"
const LABELS: Array[String] = ["WarmWindows","CoolWindows","UnlitWindows"]

static func read_catalog(path: String = CATALOG) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary or parsed.get("schema",0)!=1:
		push_error("Missing or invalid material catalog")
		return {}
	return parsed

static func bind(building: Node3D) -> Dictionary:
	# Compatibility wrapper for the historical capture contract only.
	return bind_roles(building, read_catalog(), LABELS)

static func bind_roles(building: Node3D, catalog: Dictionary, labels: Array[String]) -> Dictionary:
	var materials: Dictionary = {}
	if catalog.is_empty() or not catalog.get("bindings") is Dictionary or not catalog.get("materials") is Dictionary:
		return materials
	for label: String in labels:
		if not catalog["bindings"].has(label) or not catalog["materials"].has(catalog["bindings"][label]):
			push_error("Missing material binding: "+label)
			return {}
		var mesh := building.find_child(label,true,false) as MeshInstance3D
		if mesh == null:
			push_error("Missing material role: "+label)
			continue
		var original := mesh.get_active_material(0) as StandardMaterial3D
		if original == null:
			push_error("Missing role material: "+label)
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
		m.set_meta("gotham_emission_strength",strength)
		m.set_meta("gotham_material_id",id)
		mesh.material_override = m
		materials[label] = m
	return materials

static func set_daylight(materials: Dictionary, daylight: float) -> void:
	for label: String in materials.keys():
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
