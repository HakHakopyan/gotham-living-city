extends RefCounted
const ROOT: String = "res://assets/pbr_downloaded/"
const SETS: Array[String] = ["brick", "stone", "road"]
const MAPS: Array[String] = ["albedo", "normal_gl", "roughness"]

static func available() -> bool:
	for label: String in SETS:
		for role: String in MAPS:
			if not ResourceLoader.exists(ROOT + label + "_" + role + ".jpg"):
				return false
	return true

static func make(label: String, tint: Color, meters_per_tile: Vector3, wet: bool = false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = tint
	m.roughness = 0.43 if wet else 0.9
	m.albedo_texture = load(ROOT + label + "_albedo.jpg") as Texture2D
	m.normal_enabled = true
	m.normal_texture = load(ROOT + label + "_normal_gl.jpg") as Texture2D
	m.normal_scale = 0.45 if wet else 0.85
	m.roughness_texture = load(ROOT + label + "_roughness.jpg") as Texture2D
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_triplanar_sharpness = 16.0
	m.uv1_scale = Vector3.ONE / meters_per_tile
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return m
