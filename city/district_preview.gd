extends Node3D
const Layout = preload("res://city/district_layout.gd")
const Profiles = preload("res://city/architecture_profiles.gd")
const Roofs = preload("res://city/landmark_roofs.gd")

var window_material: StandardMaterial3D
var cold_window: StandardMaterial3D
var dark_window: StandardMaterial3D
var road_material: ShaderMaterial
var rooftops: Node3D

func _ready() -> void:
	rooftops = Roofs.new()
	add_child(rooftops)
	var trim: StandardMaterial3D = _material(Color("#47505b"))
	road_material = ShaderMaterial.new()
	road_material.shader = preload("res://shaders/wet_asphalt.gdshader")
	var sidewalk: StandardMaterial3D = _material(Color("#363c43"))
	var marking: StandardMaterial3D = _material(Color("#77716a"))
	window_material = _material(Color("#83613c"))
	window_material.emission_enabled = true
	window_material.emission = Color("#ffc887")
	window_material.emission_energy_multiplier = 1.1
	cold_window = _material(Color("#466174"))
	cold_window.emission_enabled = true
	cold_window.emission = Color("#99c9e8")
	dark_window = _material(Color("#151f2c"))
	dark_window.roughness = 0.27
	_box(self, Vector3(0, -0.55, 0), Vector3(170, 1, 170), road_material)
	for road: float in Layout.ROAD_CENTERS:
		for i: int in range(-8, 9):
			_box(self, Vector3(road, 0.012, i * 9.0), Vector3(0.12, 0.025, 3.2), marking)
			_box(self, Vector3(i * 9.0, 0.012, road), Vector3(3.2, 0.025, 0.12), marking)

	var windows: Array[Transform3D] = []
	var cool: Array[Transform3D] = []
	var unlit: Array[Transform3D] = []
	for b: Dictionary in Layout.buildings():
		var id: String = String(b["id"])
		var profile: Dictionary = Profiles.profile(id)
		var stone := ShaderMaterial.new()
		stone.shader = preload("res://shaders/masonry.gdshader")
		stone.set_shader_parameter("stone_color", Color(String(profile.get("stone", "#66686b"))))
		stone.set_shader_parameter("block_width", float(profile.get("width", 1.15)))
		stone.set_shader_parameter("block_height", float(profile.get("height", 0.48)))
		var origin := Vector3(float(b["x"]), 0.0, float(b["z"]))
		var w: float = float(b["w"])
		var d: float = float(b["d"])
		var h: float = float(b["h"])
		var building := Node3D.new()
		building.name = StringName(b["id"])
		add_child(building)
		building.position = origin
		_box(building, Vector3(0, 0.1, 0), Vector3(30, 0.3, 30), sidewalk)
		_box(building, Vector3(0, h * 0.5 + 0.3, 0), Vector3(w, h, d), stone)
		for y: float in [0.8, h * 0.52, h - 1.0]:
			_box(building, Vector3(0, y, 0), Vector3(w + 0.65, 0.4, d + 0.65), trim)
		rooftops.decorate(building, id, w, d, h)
		for floor_index: int in range(1, int(h / 3.7)):
			var y: float = float(floor_index) * 3.7
			for col: int in range(-3, 4):
				var offset: float = float(col) * 2.8
				if floor_index == 1 and col == 0:
					continue
				for sign_value: float in [-1.0, 1.0]:
					var front := origin + Vector3(offset, y, sign_value * (d * 0.5 + 0.04))
					var side := origin + Vector3(sign_value * (w * 0.5 + 0.04), y, offset)
					var key: int = posmod(floor_index * 19 + col * 11 + int(h) + int(sign_value) * 7, 11)
					var group: Array[Transform3D] = unlit if key < 5 else (cool if key < 7 else windows)
					group.append(Transform3D(Basis.IDENTITY, front))
					group.append(Transform3D(Basis(Vector3.UP, PI * 0.5), side))
	_add_windows(windows, window_material, "WarmWindows")
	_add_windows(cool, cold_window, "CoolWindows")
	_add_windows(unlit, dark_window, "UnlitWindows")

func set_daylight(day: float, hour: float) -> void:
	window_material.emission_energy_multiplier = lerpf(1.7, 0.035, day)
	cold_window.emission_energy_multiplier = lerpf(0.95, 0.025, day)
	road_material.set_shader_parameter("night", 1.0-day)
	rooftops.set_hour(hour)

func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material

func _box(parent: Node3D, at: Vector3, size: Vector3, material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	parent.add_child(instance)
	instance.position = at

func _add_windows(transforms: Array[Transform3D], material: Material, label: String) -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(1.05, 2.0, 0.06)
	mesh.material = material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for i: int in range(transforms.size()):
		batch.set_instance_transform(i, transforms[i])
	var instance := MultiMeshInstance3D.new()
	instance.name = label
	instance.multimesh = batch
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
