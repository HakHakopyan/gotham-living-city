extends SceneTree
const Layout = preload("res://city/district_layout.gd")
const Route = preload("res://engine/camera/camera_route.gd")
const Street = preload("res://engine/camera/street_route.gd")
const Profiles = preload("res://city/architecture_profiles.gd")
const PBR = preload("res://city/pbr_materials.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
var failures: int = 0

func _initialize() -> void:
	var first: Array[Dictionary] = Layout.buildings()
	var second: Array[Dictionary] = Layout.buildings()
	_check(first == second and first.size() == 8, "fixed layout")
	var ids: Dictionary = {}
	for b: Dictionary in first:
		_check(not ids.has(b["id"]), "unique building id")
		ids[b["id"]] = true
		for road: float in Layout.ROAD_CENTERS:
			_check(absf(float(b["x"]) - road) >= float(b["w"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of north-south roads")
			_check(absf(float(b["z"]) - road) >= float(b["d"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of east-west roads")
	first[0]["h"] = -1.0
	_check(Layout.buildings() == second, "layout copy cannot mutate canonical data")
	for active: Dictionary in second:
		_check(not active.get("retired", false), "retired content is not rendered")
	_check(Route.position_at(0.0).is_equal_approx(Route.position_at(Route.DURATION)), "camera loop")
	_check(Route.target_at(0.0).is_equal_approx(Route.target_at(Route.DURATION)), "target loop")
	for i: int in range(960):
		var p: Vector3 = Route.position_at(float(i) / 10.0)
		_check(Vector2(p.x, p.z).length() > 99.0 and p.y > 0.0, "exterior camera clearance")
	_check(Clock.daylight(12.0) > 0.99 and Clock.daylight(0.0) < 0.01, "day and night")
	_check(is_equal_approx(Clock.daylight(2.0), Clock.daylight(26.0)), "clock wraps")
	_check(Clock.twilight(6.0) > Clock.twilight(12.0), "dawn")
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
		# Exact legacy geometry is checked by the separate pinned producer gate.
	var lab_script = load("res://city/world_lab.gd")
	var lab = lab_script.new()
	_check(lab.setup(OS.get_environment("GOTHAM_REQUIRE_BLENDER") == "1"), "World Lab builds from diagnostic definition")
	if lab.ready_ok:
		_check(lab.entities.size() == 8, "World Lab complete entity contract")
		_check(lab.entities["road_demo_01"].position.z == -22.0, "World Lab canonical road")
		lab.set_conditions(12,0)
		var day_energy: float = lab.sun.light_energy
		lab.set_conditions(0,1)
		_check(lab.sun.light_energy < day_energy and lab.lamp.light_energy > 0 and lab.road.roughness < .5, "World Lab world-space lighting and wet response")
		var before: Vector3 = lab.person.position
		lab.set_time(2)
		_check(lab.person.position != before, "World Lab pedestrian moves")
		lab.set_effects(true,false,false,false)
		_check(lab.probe == null and not lab.environment.fog_enabled and lab.road.roughness > .8, "World Lab independent reflection and atmosphere switches")
		lab.set_effects(true,true,true,true)
		_check(lab.probe != null and lab.probe.update_mode == ReflectionProbe.UPDATE_ONCE and lab.environment.fog_enabled, "World Lab bounded probe and fog")
		var lamp_energy: float = lab.lamp.light_energy
		lab.camera.position += Vector3(2,1,1)
		_check(lab.lamp.light_energy == lamp_energy, "World Lab light independent of camera")
	lab.free()
	# Generic scene setup uses a synthetic layout with arbitrary identities.
	var synthetic = lab_script.new()
	var entities: Array[Dictionary] = []
	var index: int = 0
	for kind: String in ["building","road","sidewalk","vehicle","street_light","traffic_light","pedestrian","vegetation"]:
		var row := {"id":"fixture_"+str(index),"kind":kind,"position":[float(index),0.0,0.0]}
		if kind in ["road","sidewalk"]:
			row["size"] = [20.0,.2,3.0]
		entities.append(row)
		index += 1
	var sample := {"schema":1,"scope":"isolated_s01_diagnostic","units":"m","entities":entities}
	_check(synthetic.setup_scene(sample,null,false,{},[]) and synthetic.entities.size()==8 and synthetic.entities.has("fixture_0"),"arbitrary diagnostic entity IDs")
	synthetic.free()
	# Actual prepared scene binding with a new semantic role and two IDs.
	var binder = preload("res://city/hero_materials.gd")
	for role: String in ["FixtureA","FixtureB"]:
		var sample_root := Node3D.new()
		var part := MeshInstance3D.new()
		part.name = role
		var box := BoxMesh.new()
		box.material = StandardMaterial3D.new()
		part.mesh = box
		sample_root.add_child(part)
		var labels: Array[String] = [role]
		var definition := {"bindings":{role:"fixture_material"},"materials":{"fixture_material":{"base_color":"#84776A","roughness":.7,"metallic":.1,"emission_color":"#FFE0A0","emission_strength":2.0}}}
		var bound: Dictionary = binder.bind_roles(sample_root,definition,labels)
		_check(bound.has(role), "arbitrary material role bound")
		if bound.has(role):
			binder.set_daylight(bound,0.0)
			_check(is_equal_approx(bound[role].emission_energy_multiplier,2.0), "emission contract at night")
			binder.set_daylight(bound,1.0)
			_check(is_zero_approx(bound[role].emission_energy_multiplier), "emission contract at day")
		sample_root.free()
	print("Failures: ", failures)
	quit(0 if failures == 0 else 1)

func _check(condition: bool, label: String) -> void:
	if not condition:
		failures += 1
		push_error(label)
