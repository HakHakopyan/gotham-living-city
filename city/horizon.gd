extends Node3D
const Profiles = preload("res://city/architecture_profiles.gd")
var facade: ShaderMaterial

func _ready() -> void:
	var ground := BoxMesh.new()
	ground.size = Vector3(720.0, 0.5, 720.0)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#181e25")
	material.roughness = 0.9
	ground.material = material
	var plane := MeshInstance3D.new()
	plane.mesh = ground
	plane.position.y = -0.85
	add_child(plane)
	facade = ShaderMaterial.new()
	facade.shader = preload("res://shaders/distant_facade.gdshader")
	var cube := BoxMesh.new()
	cube.size = Vector3.ONE
	cube.material = facade
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = cube
	var data: Array[Dictionary] = Profiles.skyline()
	batch.instance_count = data.size()
	for i: int in range(data.size()):
		var b: Dictionary = data[i]
		var size := Vector3(float(b["w"]), float(b["h"]), float(b["d"]))
		batch.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(size), Vector3(float(b["x"]), size.y * 0.5 - 0.5, float(b["z"]))))
	var node := MultiMeshInstance3D.new()
	node.multimesh = batch
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func set_daylight(day: float) -> void:
	if facade != null:
		facade.set_shader_parameter("night", 1.0 - day)
