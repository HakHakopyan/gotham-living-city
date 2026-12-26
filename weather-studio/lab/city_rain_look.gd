extends RefCounted
## Research-only host profile. Empty dictionary means leave the existing effect unchanged.
static func resolve(project_id: String, data: Variant) -> Dictionary:
	if not data is Dictionary or data.get("version") != 1 or not data.get("projects") is Dictionary:
		return {}
	var profile: Variant = data["projects"].get(project_id, {})
	if not profile is Dictionary or profile.is_empty():
		return {}
	return validate(profile)

static func validate(profile: Dictionary) -> Dictionary:
	var intensity: Variant = profile.get("visual_intensity")
	if not (intensity is int or intensity is float) or not is_finite(float(intensity)) or intensity < 0 or intensity > 1:
		return {}
	for key in ["lamp_color", "puddle_warm", "puddle_cool"]:
		var color: Variant = profile.get(key)
		if not color is Array or color.size() != 3:
			return {}
		for channel in color:
			if not (channel is int or channel is float) or not is_finite(float(channel)) or channel < 0 or channel > 1:
				return {}
	return profile.duplicate(true)

static func apply(effect: CinematicSnow, profile: Dictionary) -> void:
	if profile.is_empty():
		return
	var color: Array = profile["lamp_color"]
	for child in effect.get_children():
		if child is MultiMeshInstance3D:
			var material := child.multimesh.mesh.material as ShaderMaterial
			material.set_shader_parameter("lamp_color", Vector3(color[0], color[1], color[2]))
