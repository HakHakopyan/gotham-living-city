class_name CinematicSnow
extends Node3D
## GPU analytic motion; immutable instance transforms, three draw batches.
const COUNTS: Array[int] = [64,320,420]
const SHADER = preload("res://addons/weather_studio/shaders/cinematic_snow.gdshader")
var _materials: Array[ShaderMaterial] = []
var _batches: Array[MultiMesh] = []
var _clock: float = 0.0

func configure(seed_value: int, lamp: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for layer in 3:
		var mesh := QuadMesh.new()
		mesh.size = Vector2.ONE
		var material := ShaderMaterial.new()
		material.shader = SHADER
		material.set_shader_parameter("layer_index",float(layer))
		material.set_shader_parameter("lamp_position",lamp)
		mesh.material = material
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.use_custom_data = true
		batch.mesh = mesh
		batch.instance_count = COUNTS[layer]
		batch.custom_aabb = AABB(Vector3(-9,-1,-25),Vector3(18,12,35))
		var zmin := lerpf(-3.0,-24.0,float(layer)*0.5)
		var span := lerpf(9.0,19.0,float(layer)*0.5)
		for i in COUNTS[layer]:
			batch.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(rng.randf_range(-8,8),rng.randf_range(0,9),rng.randf_range(zmin,zmin+span))))
			batch.set_instance_custom_data(i,Color(rng.randf(),rng.randf(),rng.randf(),rng.randf()))
		var node := MultiMeshInstance3D.new()
		node.multimesh = batch
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_materials.append(material)
		_batches.append(batch)

func advance(delta: float, intensity: float, wind: Vector3, quality: float = 1.0) -> void:
	if not is_finite(delta) or delta < 0.0 or delta > 0.1 or not wind.is_finite() or not is_finite(intensity) or not is_finite(quality):
		return
	_clock += delta
	for i in _materials.size():
		_batches[i].visible_instance_count = int(float(COUNTS[i])*clampf(quality,0.0,1.0))
		_materials[i].set_shader_parameter("clock_seconds",_clock)
		_materials[i].set_shader_parameter("intensity",clampf(intensity,0.0,1.0))
		_materials[i].set_shader_parameter("wind_mps",wind)
