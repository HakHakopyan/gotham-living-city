extends RefCounted
## N03b: direct the same bounded canopy practical outward onto the approach.
## Godot spot local -Z; negative pitch beyond -90 degrees points down and streetward.
const POSITION := Vector3(0.0, 3.70, 13.42)
const ROTATION := Vector3(-110.0, 0.0, 0.0)
const NIGHT_ENERGY := 3.4
const LIGHT_RANGE := 7.0

static func create(parent: Node3D) -> SpotLight3D:
	var light := SpotLight3D.new()
	light.name = "HeroEntrancePractical"
	parent.add_child(light)
	light.position = POSITION
	light.rotation_degrees = ROTATION
	light.light_color = Color("#e6b278")
	light.spot_range = LIGHT_RANGE
	light.spot_angle = 52.0
	light.spot_attenuation = 1.5
	light.spot_angle_attenuation = 1.0
	light.shadow_enabled = false
	set_daylight(light, 1.0)
	return light

static func set_daylight(light: SpotLight3D, daylight: float) -> void:
	if light == null:
		return
	light.light_energy = NIGHT_ENERGY * (1.0 - clampf(daylight, 0.0, 1.0))
	light.visible = light.light_energy > 0.0
