class_name CinematicSnow
extends Node3D
## GPU analytic motion; immutable instance transforms, three draw batches.
const COUNTS: Array[int] = [64,320,420]
const SHADER = preload("../shaders/cinematic_snow.gdshader")
var _materials: Array[ShaderMaterial] = []
var _batches: Array[MultiMesh] = []
var _clock: float = 0.0
var _wind_offsets: Array[Vector2] = []
var _phase_origin := Vector3.ZERO

func configure(seed_value: int, lamp: Vector3) -> void:
	if not _batches.is_empty() or not is_inside_tree() or not lamp.is_finite():
		return
	_phase_origin = global_position
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for layer in 3:
		var mesh := QuadMesh.new()
		mesh.size = Vector2.ONE
		var material := ShaderMaterial.new()
		material.shader = SHADER
		material.set_shader_parameter("layer_index",float(layer))
		material.set_shader_parameter("lamp_position",lamp)
		material.set_shader_parameter("volume_origin",global_position)
		material.set_shader_parameter("phase_origin",_phase_origin)
		mesh.material = material
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.use_custom_data = true
		batch.mesh = mesh
		batch.instance_count = COUNTS[layer]
		batch.visible_instance_count = 0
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
		_wind_offsets.append(Vector2.ZERO)

## Host positions this axis-aligned volume near the camera, in world metres.
## Seed positions remain world-anchored; only the wrapping bounds move.
func set_volume_anchor(anchor: Vector3) -> bool:
	if not is_inside_tree() or _batches.is_empty() or not anchor.is_finite():
		return false
	global_position = anchor
	for material in _materials:
		material.set_shader_parameter("volume_origin",anchor)
	return true

func visible_flakes() -> int:
	var total := 0
	for batch in _batches:
		total += batch.visible_instance_count
	return total

func advance(delta: float, intensity: float, wind: Vector3, quality: float = 1.0) -> void:
	if not is_finite(delta) or delta < 0.0 or delta > 0.1 or not wind.is_finite() or not is_finite(intensity) or not is_finite(quality):
		return
	_clock += delta
	var density := clampf(intensity,0.0,1.0)*clampf(quality,0.0,1.0)
	for i in _materials.size():
		var span := lerpf(9.0,19.0,float(i)*0.5)
		var drift := _wind_offsets[i]+Vector2(wind.x,wind.z)*delta
		_wind_offsets[i] = Vector2(fposmod(drift.x,16.0),fposmod(drift.y,span))
		var count := int(float(COUNTS[i])*density)
		if _batches[i].visible_instance_count != count:
			_batches[i].visible_instance_count = count
		if count == 0:
			continue
		_materials[i].set_shader_parameter("clock_seconds",_clock)
		_materials[i].set_shader_parameter("wind_offset_m",_wind_offsets[i])

## Same bounded GPU batches for rain and snow; no extra per-drop CPU work.
func set_rain_mode(rain: bool) -> void:
	for material in _materials:
		material.set_shader_parameter("rain_mode",rain)
