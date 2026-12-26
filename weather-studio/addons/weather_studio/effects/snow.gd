class_name WeatherSnow
extends Node3D
## CPU reference renderer; bounded, seeded, world-space particles.
@export var weather: WeatherState = WeatherState.new()
@export var active: bool = true
var surfaces: WeatherSurfaceRegistry
const COUNT: int = 480
const STEP: float = 1.0 / 60.0
var _rng := RandomNumberGenerator.new()
var _positions := PackedVector3Array()
var _sizes := PackedFloat32Array()
var _phase := PackedFloat32Array()
var _time: float = 0.0
var _acc: float = 0.0
var _mesh: MultiMesh
func _ready() -> void:
	if not weather.is_valid():
		push_error("Invalid weather state")
		set_process(false)
		return
	_rng.seed = weather.seed
	_mesh = MultiMesh.new()
	_mesh.transform_format = MultiMesh.TRANSFORM_3D
	var flake := SphereMesh.new()
	flake.radial_segments = 5
	flake.rings = 3
	flake.radius = 0.5
	flake.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.82, 0.88, 0.96)
	mat.roughness = 0.9
	flake.material = mat
	_mesh.mesh = flake
	_mesh.instance_count = COUNT
	var node := MultiMeshInstance3D.new()
	node.multimesh = _mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	for i in COUNT:
		_positions.append(Vector3(_rng.randf_range(-6,6), _rng.randf_range(0,8), _rng.randf_range(-10,4)))
		_sizes.append(_rng.randf_range(0.018,0.065))
		_phase.append(_rng.randf_range(0,TAU))
	_draw()
func _process(delta: float) -> void:
	if not active or not weather.is_valid():
		return
	step_reference(delta)
func step_reference(delta: float) -> void:
	if _mesh == null or not weather.is_valid() or not is_finite(delta) or delta <= 0.0:
		return
	_acc += minf(delta, 0.1)
	while _acc >= STEP:
		advance(STEP)
		_acc -= STEP
	_draw()
func advance(dt: float) -> void:
	_time += dt
	var batch: Array[Dictionary] = []
	if surfaces != null:
		batch = surfaces.contact_batch()
	for i in _positions.size():
		var p := _positions[i]
		var previous := p
		var phase := _phase[i]
		p += (weather.wind + Vector3(sin(_time*1.3+phase)*0.45, -0.55-_sizes[i]*8.0, cos(_time+phase)*0.25))*dt
		if surfaces != null and surfaces.first_hit_batch(to_global(previous), to_global(p), batch) >= 0.0:
			p.y = 7.999
		p.x = wrapf(p.x,-6,6)
		p.y = wrapf(p.y,0,8)
		p.z = wrapf(p.z,-10,4)
		_positions[i] = p
func _draw() -> void:
	_mesh.visible_instance_count = int(COUNT * weather.intensity)
	for i in _mesh.visible_instance_count:
		var s := _sizes[i]
		var b := Basis.from_euler(Vector3(_phase[i],_time+_phase[i],0)).scaled(Vector3(s,s*0.65,s))
		_mesh.set_instance_transform(i,Transform3D(b,_positions[i]))
func snapshot() -> PackedVector3Array:
	return _positions.duplicate()
