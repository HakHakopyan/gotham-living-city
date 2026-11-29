extends Node3D
## Decorative geometry only: the canonical building footprints and roads stay fixed.
const Layout = preload("res://city/district_layout.gd")

func _ready() -> void:
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#62626a")
	stone.roughness = 0.82
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color("#242e38")
	var brass := StandardMaterial3D.new()
	brass.albedo_color = Color("#b09062")
	brass.emission_enabled = true
	brass.emission = Color("#ffd199")
	brass.emission_energy_multiplier = 1.5
	var ribs: Array[Transform3D] = []
	var frames: Array[Transform3D] = []
	var caps: Array[Transform3D] = []
	var poles: Array[Transform3D] = []
	var lamps: Array[Transform3D] = []
	for b: Dictionary in Layout.buildings():
		var x: float = float(b["x"])
		var z: float = float(b["z"])
		var w: float = float(b["w"])
		var d: float = float(b["d"])
		var h: float = float(b["h"])
		if String(b["id"]) == "old_01" and ResourceLoader.exists("res://assets/generated/old_01.glb"):
			for side: float in [-1.0, 1.0]:
				var lamp_p := Vector3(x + side * 13.8, 0.0, z + 13.8)
				poles.append(_t(lamp_p + Vector3(0, 2.9, 0), Vector3(0.16, 5.4, 0.16)))
				lamps.append(_t(lamp_p + Vector3(0, 5.7, 0), Vector3(0.55, 0.35, 0.55)))
			continue
		for side: float in [-1.0, 1.0]:
			for offset: float in [-9.8, -4.2, 1.4, 7.0, 9.8]:
				ribs.append(_t(Vector3(x + offset, h * 0.5, z + side * (d * 0.5 + 0.08)), Vector3(0.32, h - 1.0, 0.32)))
				ribs.append(_t(Vector3(x + side * (w * 0.5 + 0.08), h * 0.5, z + offset), Vector3(0.32, h - 1.0, 0.32)))
			for floor_index: int in range(1, int(h / 3.7)):
				var y: float = float(floor_index) * 3.7
				for col: int in range(-3, 4):
					var off: float = float(col) * 2.8
					if floor_index == 1 and col == 0:
						continue
					frames.append(_t(Vector3(x + off, y - 1.12, z + side * (d * 0.5 + 0.1)), Vector3(1.5, 0.24, 0.48)))
					frames.append(_t(Vector3(x + side * (w * 0.5 + 0.1), y - 1.12, z + off), Vector3(0.48, 0.24, 1.5)))
		for sx: float in [-1.0, 1.0]:
			for sz: float in [-1.0, 1.0]:
				caps.append(_t(Vector3(x + sx * (w * 0.5 - 1.2), h + 1.6, z + sz * (d * 0.5 - 1.2)), Vector3(1.1, 3.2, 1.1)))
		for side: float in [-1.0, 1.0]:
			var p := Vector3(x + side * 13.8, 0.0, z + 13.8)
			poles.append(_t(p + Vector3(0, 2.9, 0), Vector3(0.16, 5.4, 0.16)))
			lamps.append(_t(p + Vector3(0, 5.7, 0), Vector3(0.55, 0.35, 0.55)))
	_batch("Pilasters", ribs, stone)
	_batch("WindowSills", frames, stone)
	_batch("RoofPinnacles", caps, stone)
	_batch("LampPosts", poles, dark)
	_batch("LampHeads", lamps, brass)
	# Four bounded, shadowless lights for the benchmark; avoid lighting every lamp.
	for p: Vector3 in [Vector3(-22, 5, -22), Vector3(22, 5, -22), Vector3(-22, 5, 22), Vector3(22, 5, 22)]:
		var light := OmniLight3D.new()
		light.position = p
		light.light_color = Color("#ffd1a0")
		light.light_energy = 2.1
		light.omni_range = 20.0
		light.shadow_enabled = false
		add_child(light)

func _t(at: Vector3, size: Vector3) -> Transform3D:
	return Transform3D(Basis.IDENTITY.scaled(size), at)

func _batch(label: String, transforms: Array[Transform3D], material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3.ONE
	mesh.material = material
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i: int in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
	var node := MultiMeshInstance3D.new()
	node.name = label
	node.multimesh = mm
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
