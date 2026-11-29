extends Node3D
const Layout = preload("res://city/district_layout.gd")

var window_material: StandardMaterial3D

func _ready() -> void:
	var stone := ShaderMaterial.new()
	stone.shader = preload("res://shaders/masonry.gdshader")
	var roof: StandardMaterial3D = _material(Color("#202731"))
	var trim: StandardMaterial3D = _material(Color("#47505b"))
	var asphalt := ShaderMaterial.new()
	asphalt.shader = preload("res://shaders/wet_asphalt.gdshader")
	var sidewalk: StandardMaterial3D = _material(Color("#363c43"))
	var marking: StandardMaterial3D = _material(Color("#77716a"))
	window_material = _material(Color("#83613c"))
	window_material.emission_enabled = true
	window_material.emission = Color("#ffc887")
	window_material.emission_energy_multiplier = 1.1
	_box(self, Vector3(0, -0.55, 0), Vector3(170, 1, 170), asphalt)
	for road: float in Layout.ROAD_CENTERS:
		for i: int in range(-8, 9):
			_box(self, Vector3(road, 0.012, i * 9.0), Vector3(0.12, 0.025, 3.2), marking)
			_box(self, Vector3(i * 9.0, 0.012, road), Vector3(3.2, 0.025, 0.12), marking)

	var windows: Array[Transform3D] = []
	for b: Dictionary in Layout.buildings():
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
		_box(building, Vector3(0, h + 2.0, 0), Vector3(w * 0.72, 4.0, d * 0.72), roof)
		_box(building, Vector3(0, h + 5.2, 0), Vector3(w * 0.45, 2.4, d * 0.45), roof)
		if h > 60.0:
			_box(building, Vector3(0, h + 9.0, 0), Vector3(1.5, 6.0, 1.5), trim)
		for floor_index: int in range(1, int(h / 3.7)):
			var y: float = float(floor_index) * 3.7
			for col: int in range(-3, 4):
				var offset: float = float(col) * 2.8
				if (floor_index * 3 + col + int(h)) % 5 == 0:
					continue
				for sign_value: float in [-1.0, 1.0]:
					var front := origin + Vector3(offset, y, sign_value * (d * 0.5 + 0.04))
					var side := origin + Vector3(sign_value * (w * 0.5 + 0.04), y, offset)
					windows.append(Transform3D(Basis.IDENTITY, front))
					windows.append(Transform3D(Basis(Vector3.UP, PI * 0.5), side))
	_add_windows(windows)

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

func _add_windows(transforms: Array[Transform3D]) -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(1.05, 2.0, 0.06)
	mesh.material = window_material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for i: int in range(transforms.size()):
		batch.set_instance_transform(i, transforms[i])
	var instance := MultiMeshInstance3D.new()
	instance.name = "FacadeWindows"
	instance.multimesh = batch
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
