extends RefCounted
## Canonical catalog; the GLB and runtime use the same material IDs.
const HERO_MANIFEST = "res://assets/generated/manifest.json"
const CATALOG = "res://assets/materials/catalog.json"
const LABELS: Array[String] = ["WarmWindows","CoolWindows","UnlitWindows"]
# Local S01 rain/dry experiment: existing source texture maps and metalness stay intact.
const SURFACES: Array[String] = ["Stone", "Metal"]
const REFERENCE_WETNESS := 0.65
const WET_ROUGHNESS := {"Stone": 0.55, "Metal": 0.27}
const WET_DARKEN := {"Stone": 0.78, "Metal": 0.88}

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

static func bind_surfaces(building: Node3D) -> Dictionary:
	var surfaces: Dictionary = {}
	var catalog: Dictionary = read_catalog()
	if catalog.is_empty():
		return surfaces
	for label: String in SURFACES:
		var mesh := building.find_child(label, true, false) as MeshInstance3D
		if mesh == null:
			push_error("Missing hero surface group: " + label)
			continue
		var original := mesh.get_active_material(0) as StandardMaterial3D
		if original == null:
			push_error("Unsupported hero surface material: " + label)
			continue
		var mat := original.duplicate() as StandardMaterial3D
		mat.set_meta("gotham_material_id", String(catalog["bindings"][label]))
		mat.set_meta("gotham_dry_albedo", mat.albedo_color)
		mat.set_meta("gotham_dry_roughness", mat.roughness)
		mat.set_meta("gotham_dry_normal", mat.normal_scale)
		mesh.material_override = mat
		surfaces[label] = mat
	set_surface_wetness(surfaces, 0.0)
	return surfaces

static func set_surface_wetness(surfaces: Dictionary, wetness: float) -> void:
	if not is_finite(wetness):
		push_error("Invalid surface wetness")
		return
	var amount: float = clampf(wetness, 0.0, 1.0)
	for label: String in SURFACES:
		if not surfaces.has(label):
			continue
		var mat: StandardMaterial3D = surfaces[label]
		var dry_color: Color = mat.get_meta("gotham_dry_albedo")
		var darkening: float = float(WET_DARKEN[label])
		var wet_color := Color(dry_color.r * darkening, dry_color.g * darkening, dry_color.b * darkening, dry_color.a)
		mat.albedo_color = dry_color.lerp(wet_color, amount)
		mat.roughness = lerpf(float(mat.get_meta("gotham_dry_roughness")), float(WET_ROUGHNESS[label]), amount)
		var dry_normal: float = float(mat.get_meta("gotham_dry_normal"))
		# Water fills fine stone pores; it cannot turn limestone into a metal.
		mat.normal_scale = lerpf(dry_normal, dry_normal * (0.72 if label == "Stone" else 1.0), amount)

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
