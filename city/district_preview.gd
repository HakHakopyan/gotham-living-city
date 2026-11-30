extends Node3D
const Layout = preload("res://city/district_layout.gd")
const Profiles = preload("res://city/architecture_profiles.gd")
const Roofs = preload("res://city/landmark_roofs.gd")
const PBR = preload("res://city/pbr_materials.gd")
const HeroMaterials = preload("res://city/hero_materials.gd")
const SurfaceState = preload("res://engine/materials/surface_state.gd")
const HeroPractical = preload("res://engine/lighting/hero_practical.gd")
const BLENDER_ASSET: String = "res://assets/generated/old_01.glb"

var hero_glazing: Dictionary = {}
var hero_surfaces: Dictionary = {}
var hero_practical: SpotLight3D
var window_material: StandardMaterial3D
var cold_window: StandardMaterial3D
var dark_window: StandardMaterial3D
var road_material: ShaderMaterial
var rooftops: Roofs
var pbr_available: bool = false
var pbr_enabled: bool = false
var pbr_targets: Array[MeshInstance3D] = []
var pbr_overrides: Array[Material] = []

func _ready() -> void:
	pbr_available = PBR.available()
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
	var road_mesh: MeshInstance3D = _box(self, Vector3(0, -0.55, 0), Vector3(170, 1, 170), road_material)
	if pbr_available:
		_register_pbr(road_mesh, PBR.make("road", Color("#777d86"), Vector3(3.0, 3.0, 3.0), true))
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
		if id == "old_01" and ResourceLoader.exists(BLENDER_ASSET):
			_add_blender_building(building)
			continue
		var wall_mesh: MeshInstance3D = _box(building, Vector3(0, h * 0.5 + 0.3, 0), Vector3(w, h, d), stone)
		if pbr_available:
			var brick: bool = id.begins_with("old_") or id.begins_with("south_")
			var label: String = "brick" if brick else "stone"
			var tile := Vector3(2.0, 1.0, 2.0) if brick else Vector3(2.5, 2.5, 2.5)
			var tint: Color = Color(String(profile.get("stone", "#66686b"))).lightened(0.47)
			_register_pbr(wall_mesh, PBR.make(label, tint, tile))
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
					var key: int = posmod(floor_index * 19 + col * 7 + int(h) + int(sign_value) * 7, 11)
					var group: Array[Transform3D] = unlit if key < 5 else (cool if key < 7 else windows)
					group.append(Transform3D(Basis.IDENTITY, front))
					group.append(Transform3D(Basis(Vector3.UP, PI * 0.5), side))
	_add_windows(windows, window_material, "WarmWindows")
	_add_windows(cool, cold_window, "CoolWindows")
	_add_windows(unlit, dark_window, "UnlitWindows")
	set_pbr_enabled(pbr_available)

func _add_blender_building(parent: Node3D) -> void:
	var packed: PackedScene = load(BLENDER_ASSET) as PackedScene
	if packed == null:
		push_error("Blender asset is not an imported PackedScene")
		return
	var asset := packed.instantiate() as Node3D
	asset.name = "BlenderArchitecture"
	parent.add_child(asset)
	hero_glazing = HeroMaterials.bind(asset)
	hero_surfaces = SurfaceState.bind(asset, HeroMaterials.surface_bindings())
	if hero_surfaces.size() != HeroMaterials.SURFACES.size():
		push_error("Incomplete generic facade surface binding")
	# Same fixed S01 rain reference as before; no city-wide weather simulation.
	SurfaceState.set_wetness(hero_surfaces, HeroMaterials.REFERENCE_WETNESS)
	hero_practical = HeroPractical.create(parent)

func _register_pbr(target: MeshInstance3D, material: Material) -> void:
	pbr_targets.append(target)
	pbr_overrides.append(material)

func set_pbr_enabled(enabled: bool) -> void:
	pbr_enabled = enabled and pbr_available
	for i: int in range(pbr_targets.size()):
		pbr_targets[i].material_override = pbr_overrides[i] if pbr_enabled else null

func set_daylight(day: float, hour: float) -> void:
	HeroMaterials.set_daylight(hero_glazing,day)
	HeroPractical.set_daylight(hero_practical,day)
	window_material.emission_energy_multiplier = lerpf(1.7, 0.035, day)
	cold_window.emission_energy_multiplier = lerpf(0.95, 0.025, day)
	road_material.set_shader_parameter("night", 1.0-day)
	rooftops.set_hour(hour)

func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material

func _box(parent: Node3D, at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	parent.add_child(instance)
	instance.position = at
	return instance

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
