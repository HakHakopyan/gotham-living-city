extends SceneTree
const Layout = preload("res://city/district_layout.gd")
const Route = preload("res://engine/camera/camera_route.gd")
const Street = preload("res://engine/camera/street_route.gd")
const Profiles = preload("res://city/architecture_profiles.gd")
const PBR = preload("res://city/pbr_materials.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
const HeroPractical = preload("res://engine/lighting/hero_practical.gd")
const HeroMaterials = preload("res://city/hero_materials.gd")
const SurfaceState = preload("res://engine/materials/surface_state.gd")
var failures: int = 0

func _initialize() -> void:
	var first: Array[Dictionary] = Layout.buildings()
	var second: Array[Dictionary] = Layout.buildings()
	_check(first == second and first.size() == 9, "fixed layout")
	var ids: Dictionary = {}
	for b: Dictionary in first:
		_check(not ids.has(b["id"]), "unique building id")
		ids[b["id"]] = true
		for road: float in Layout.ROAD_CENTERS:
			_check(absf(float(b["x"]) - road) >= float(b["w"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of north-south roads")
			_check(absf(float(b["z"]) - road) >= float(b["d"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of east-west roads")
	first[0]["h"] = -1.0
	_check(Layout.buildings() == second, "layout copy cannot mutate canonical data")
	_check(Route.position_at(0.0).is_equal_approx(Route.position_at(Route.DURATION)), "camera loop")
	_check(Route.target_at(0.0).is_equal_approx(Route.target_at(Route.DURATION)), "target loop")
	for i: int in range(960):
		var p: Vector3 = Route.position_at(float(i) / 10.0)
		_check(Vector2(p.x, p.z).length() > 99.0 and p.y > 0.0, "exterior camera clearance")
	var hero: Vector3=Vector3(float(second[0]["x"]),0.0,float(second[0]["z"]))
	_check(Route.hero_position_at(0.0,hero).is_equal_approx(Route.hero_position_at(Route.HERO_DURATION,hero)), "hero camera loop")
	for i: int in range(320):
		var pos: Vector3=Route.hero_position_at(float(i)/10.0,hero)
		_check(pos.x < hero.x-20.0 and pos.z < hero.z-20.0 and pos.y>0.0,"hero exterior arc")
		for b: Dictionary in second:
			_check(absf(pos.x-float(b["x"]))>float(b["w"])/2.0+1.0 or absf(pos.z-float(b["z"]))>float(b["d"])/2.0+1.0,"hero camera clearance")
	_check(Clock.daylight(12.0) > 0.99 and Clock.daylight(0.0) < 0.01, "day and night")
	_check(is_equal_approx(Clock.daylight(2.0), Clock.daylight(26.0)), "clock wraps")
	_check(Clock.twilight(6.0) > Clock.twilight(12.0), "dawn")
	var holder := Node3D.new()
	var entry := HeroPractical.create(holder)
	_check(holder.get_child_count()==1 and entry.get_parent()==holder, "one hero entrance practical")
	_check(entry.position.is_equal_approx(Vector3(0,3.70,13.42)), "entrance practical under canopy")
	var beam: Vector3 = Basis.from_euler(entry.rotation) * Vector3.FORWARD
	_check(beam.y < -0.90 and beam.z > 0.30, "practical aims down and toward street")
	if beam.y < 0.0:
		var footprint: Vector3 = entry.position + beam * (-entry.position.y / beam.y)
		_check(is_zero_approx(footprint.y) and footprint.z > entry.position.z + 1.0 and footprint.distance_to(entry.position) < entry.spot_range, "practical center lands beyond canopy toward sidewalk")
	_check(entry.spot_range<=7.0 and not entry.shadow_enabled, "bounded non-shadowed practical")
	_check(not entry.visible and is_zero_approx(entry.light_energy), "practical initially off")
	HeroPractical.set_daylight(entry,0.0)
	_check(entry.visible and is_equal_approx(entry.light_energy,3.4), "night entrance light")
	HeroPractical.set_daylight(entry,0.5)
	_check(entry.visible and is_equal_approx(entry.light_energy,1.7), "twilight entrance light")
	HeroPractical.set_daylight(entry,1.0)
	_check(not entry.visible and is_zero_approx(entry.light_energy), "day and diagnostic practical off")
	HeroPractical.set_daylight(entry,2.0)
	_check(not entry.visible and is_zero_approx(entry.light_energy), "daylight clamp")
	HeroPractical.set_daylight(null,0.0)
	holder.free()
	# Tiny meshes exercise the material response without downloading a GLB.
	var surface_root := Node3D.new()
	for label: String in HeroMaterials.SURFACES:
		var node := MeshInstance3D.new()
		node.name = label
		var box := BoxMesh.new()
		var baseline := StandardMaterial3D.new()
		baseline.roughness = 1.0 if label == "Stone" else 0.48
		baseline.metallic = 0.0 if label == "Stone" else 0.6
		box.material = baseline
		node.mesh = box
		surface_root.add_child(node)
	var surfaces: Dictionary = SurfaceState.bind(surface_root, HeroMaterials.surface_bindings())
	_check(surfaces.size() == 2, "stone and metal retain separate material IDs")
	if surfaces.size() == 2:
		var stone: StandardMaterial3D = surfaces["Stone"]
		var metal: StandardMaterial3D = surfaces["Metal"]
		var dry_stone: float = stone.roughness
		var dry_metal: float = metal.roughness
		var stone_metallic_before: float = stone.metallic
		var metal_metallic_before: float = metal.metallic
		SurfaceState.set_wetness(surfaces, HeroMaterials.REFERENCE_WETNESS)
		_check(stone.roughness < dry_stone and metal.roughness < dry_metal, "rain changes roughness separately")
		# StandardMaterial3D stores PBR scalars with limited precision. Compare floats
		# approximately, but require both original material coefficients to survive rain.
		_check(is_zero_approx(stone.metallic) and is_equal_approx(metal.metallic, 0.6) and is_equal_approx(stone.metallic, stone_metallic_before) and is_equal_approx(metal.metallic, metal_metallic_before), "rain does not invent metallic stone")
		_check(stone.albedo_color.r < 1.0 and metal.albedo_color.r < 1.0, "wet surfaces darken without a tint")
		SurfaceState.set_wetness(surfaces, 0.0)
		_check(is_equal_approx(stone.roughness, dry_stone) and is_equal_approx(metal.roughness, dry_metal), "dry material restoration")
		_check(stone.albedo_color.is_equal_approx(Color.WHITE) and metal.albedo_color.is_equal_approx(Color.WHITE), "dry albedo restoration")
		SurfaceState.set_wetness(surfaces, 2.0)
		_check(is_equal_approx(stone.roughness, 0.55) and is_equal_approx(metal.roughness, 0.27), "bounded wetness")
	surface_root.free()
	# Same registered response reused by unrelated mesh names/objects:
	# a vehicle panel and a kiosk frame, without creating either city object.
	var sample_roots: Array[Node3D] = []
	var sample_bindings: Array[Dictionary] = []
	for mesh_name: String in ["VehicleBody", "KioskFrame"]:
		var sample_root := Node3D.new()
		var sample_mesh := MeshInstance3D.new()
		sample_mesh.name = mesh_name
		var sample_box := BoxMesh.new()
		var sample_material := StandardMaterial3D.new()
		sample_material.roughness = 0.48
		sample_material.metallic = 0.6
		sample_box.material = sample_material
		sample_mesh.mesh = sample_box
		sample_root.add_child(sample_mesh)
		sample_roots.append(sample_root)
		sample_bindings.append(SurfaceState.bind(sample_root, {mesh_name:"bronze_patinated_01"}))
	_check(sample_bindings[0].size()==1 and sample_bindings[1].size()==1, "generic surface binding for unrelated objects")
	if sample_bindings[0].size()==1 and sample_bindings[1].size()==1:
		var vehicle_mat: StandardMaterial3D = sample_bindings[0]["VehicleBody"]
		var kiosk_mat: StandardMaterial3D = sample_bindings[1]["KioskFrame"]
		SurfaceState.set_wetness(sample_bindings[0], HeroMaterials.REFERENCE_WETNESS)
		_check(vehicle_mat != kiosk_mat and vehicle_mat.roughness < kiosk_mat.roughness, "independent object wetness state")
		_check(is_equal_approx(kiosk_mat.roughness,0.48) and is_equal_approx(kiosk_mat.metallic,0.6), "unmodified kiosk material")
		SurfaceState.set_wetness(sample_bindings[0],0.0)
		_check(is_equal_approx(vehicle_mat.roughness,kiosk_mat.roughness), "generic object dry restoration")
	for sample_root: Node3D in sample_roots:
		sample_root.free()
	for b: Dictionary in second:
		_check(not Profiles.profile(String(b["id"])).is_empty(), "stable architectural identity")
	var skyline: Array[Dictionary] = Profiles.skyline()
	_check(skyline == Profiles.skyline() and skyline.size() > 40, "fixed skyline")
	var skyline_ids: Dictionary = {}
	for b: Dictionary in skyline:
		_check(not skyline_ids.has(b["id"]), "unique skyline id")
		skyline_ids[b["id"]] = true
		_check(Vector2(float(b["x"]),float(b["z"])).length() >= 154.0, "skyline outside core orbit")
	var duration: float = Street.LENGTH / Street.SPEED
	_check(Street.position_at(0.0).distance_to(Street.position_at(duration)) < 0.001, "street loop")
	for i: int in range(1200):
		var p: Vector3 = Street.position_at(duration * float(i) / 1200.0)
		var road_distance: float = 1000.0
		for road: float in Layout.ROAD_CENTERS:
			road_distance = minf(road_distance, minf(absf(p.x-road),absf(p.z-road)))
		_check(road_distance <= Layout.ROAD_WIDTH/2.0, "street route on roads")
		for b: Dictionary in second:
			var outside_x: bool = absf(p.x-float(b["x"])) > float(b["w"])/2.0+1.0
			var outside_z: bool = absf(p.z-float(b["z"])) > float(b["d"])/2.0+1.0
			_check(outside_x or outside_z, "street camera avoids buildings")
	if OS.get_environment("GOTHAM_REQUIRE_PBR") == "1":
		_check(PBR.available(), "all nine photographic PBR maps imported")
		if PBR.available():
			for label: String in PBR.SETS:
				var m: StandardMaterial3D = PBR.make(label, Color.WHITE, Vector3.ONE)
				_check(m.albedo_texture != null and m.normal_texture != null and m.roughness_texture != null, "PBR map load " + label)
	if OS.get_environment("GOTHAM_REQUIRE_BLENDER") == "1":
		var path: String = "res://assets/generated/old_01.glb"
		_check(ResourceLoader.exists(path), "Blender GLB imported")
		if ResourceLoader.exists(path):
			var packed: PackedScene = load(path) as PackedScene
			_check(packed != null, "Blender scene load")
			if packed != null:
				var asset: Node = packed.instantiate()
				for label: String in ["WarmWindows", "CoolWindows", "UnlitWindows"]:
					_check(asset.find_child(label, true, false) is MeshInstance3D, "dynamic window " + label)
				asset.free()
		var old: Dictionary = second[0]
		_check(old["id"] == "old_01" and float(old["w"]) == 23.0 and float(old["d"]) == 25.0 and float(old["h"]) == 29.0, "authored geometry matches canonical dimensions")
	print("Failures: ", failures)
	quit(0 if failures == 0 else 1)

func _check(condition: bool, label: String) -> void:
	if not condition:
		failures += 1
		push_error(label)
