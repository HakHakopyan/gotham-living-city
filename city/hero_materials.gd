extends RefCounted
## Shared glazing policy for the real city and the isolated review scene.
const LABELS: Array[String] = ["WarmWindows","CoolWindows","UnlitWindows"]

static func bind(building: Node3D) -> Dictionary:
	var materials: Dictionary = {}
	for label: String in LABELS:
		var mesh := building.find_child(label,true,false) as MeshInstance3D
		if mesh == null:
			push_error("Missing hero window group: "+label)
			continue
		var original := mesh.get_active_material(0) as StandardMaterial3D
		if original == null:
			push_error("Missing hero window material: "+label)
			continue
		var m := original.duplicate() as StandardMaterial3D
		m.albedo_color = Color("#303843") if label == "CoolWindows" else Color("#393631")
		if label == "UnlitWindows":
			m.albedo_color = Color("#202934")
		m.roughness = 0.28
		m.metallic = 0.12
		m.emission_enabled = label != "UnlitWindows"
		m.emission = Color("#ffd09a") if label == "WarmWindows" else Color("#a5c5df")
		mesh.material_override = m
		materials[label] = m
	return materials

static func set_daylight(materials: Dictionary, daylight: float) -> void:
	for label: String in LABELS:
		if not materials.has(label):
			continue
		var m: StandardMaterial3D = materials[label]
		m.emission_energy_multiplier = (1.25 if label=="WarmWindows" else 0.65) * (1.0-clampf(daylight,0.0,1.0)) if label!="UnlitWindows" else 0.0
