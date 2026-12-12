extends SceneTree
const Look = preload("res://lab/city_rain_look.gd")
## Isolated diagnostic: external catalog/fixture, existing portable weather only.
## Usage: godot --path weather-studio --script res://lab/city_scope_capture.gd -- CATALOG FIXTURE OUTPUT [PROFILE]

func vec(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))

func fail(message: String) -> void:
	push_error(message)
	quit(1)

func _read_shelters(raw: Variant) -> Variant:
	if not raw is Array or raw.size() > WeatherState.MAX_SHELTERS:
		return null
	var boxes: Array[AABB] = []
	for entry: Variant in raw:
		if not entry is Dictionary:
			return null
		for key in ["min_m","max_m"]:
			var coordinates: Variant = entry.get(key)
			if not coordinates is Array or coordinates.size() != 3:
				return null
			for value in coordinates:
				if not (value is float or value is int):
					return null
		var lo := vec(entry["min_m"])
		boxes.append(AABB(lo, vec(entry["max_m"]) - lo))
	return boxes if WeatherState.valid_shelters(boxes) else null

func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() not in [3,4] or DisplayServer.get_name() == "headless":
		fail("Expected CATALOG FIXTURE OUTPUT [PROFILE] and a display renderer")
		return
	var catalog: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var fixture: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	if not catalog is Dictionary or not catalog.get("project") is String or not fixture is Dictionary:
		fail("Expected explicit project catalog and fixture")
		return
	var raw_shelters: Variant = fixture.get("shelters", [fixture["shelter"]] if fixture.has("shelter") else [])
	var parsed_shelters: Variant = _read_shelters(raw_shelters)
	if parsed_shelters == null:
		fail("Invalid precipitation shelter volumes")
		return
	var shelter_boxes: Array[AABB] = parsed_shelters
	var looks: Variant = null
	if args.size() == 4:
		looks = JSON.parse_string(FileAccess.get_file_as_string(args[3]))
	var glb := String(fixture.get("scene_glb", ""))
	if not FileAccess.file_exists(glb) or FileAccess.get_sha256(glb) != fixture.get("scene_glb_sha256", ""):
		fail("Fixture GLB missing or hash mismatch")
		return
	var document := GLTFDocument.new()
	var gltf := GLTFState.new()
	if document.append_from_file(glb, gltf) != OK:
		fail("Cannot read fixture GLB")
		return
	var vp := SubViewport.new()
	vp.size = Vector2i(1280, 720)
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var stage := Node3D.new()
	vp.add_child(stage)
	stage.add_child(document.generate_scene(gltf))
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.055, 0.065, 0.09)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.67, 0.8)
	env.ambient_light_energy = 0.30
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-48, -30, 0)
	light.light_energy = 0.20
	stage.add_child(light)
	var lamp := OmniLight3D.new()
	lamp.position = vec(fixture["lamp_position_m"])
	lamp.light_color = Color(1.0, 0.74, 0.42)
	lamp.light_energy = 3.0
	lamp.omni_range = 12.0
	stage.add_child(lamp)
	var registry := WeatherSurfaceRegistry.new()
	if not registry.set_shelters(shelter_boxes):
		fail("Cannot register precipitation shelters")
		return
	for zone: Dictionary in fixture["zones"]:
		var p := WeatherSurfaceProxy.new()
		p.surface_id = StringName(zone["id"])
		p.position = vec(zone["position_m"])
		var size := vec(zone["size_m"])
		p.bounds = AABB(-size * 0.5, size)
		p.exposure = float(zone["exposure"])
		p.drainage_per_second = 0.02
		stage.add_child(p)
		if not registry.register_surface(p):
			fail("Invalid surface proxy: " + str(zone["id"]))
			return
	var host := RuntimeComponentHost.new()
	host.set_process(false)
	stage.add_child(host)
	var weather := WeatherRuntimeComponent.new()
	weather.surfaces = registry
	weather.state.intensity = 0.8
	weather.state.rain_rate_mm_s = 0.0
	weather.state.snow_rate_mm_s = 0.0
	weather.state.air_temperature_c = 12.0
	if not host.register_component(weather) or not host.start():
		fail("Weather host failed to start")
		return
	for child in weather.get_children():
		if child is WeatherSnow:
			child.visible = false
	host.tick(0.1)
	var dry_snapshot: Dictionary = weather.surface_snapshot(&"road")
	weather.state.rain_rate_mm_s = 0.1
	for i in 100:
		host.tick(0.1)
	var snapshots := {}
	for zone: Dictionary in fixture["zones"]:
		snapshots[zone["id"]] = weather.surface_snapshot(StringName(zone["id"]))
	var rain := CinematicSnow.new()
	stage.add_child(rain)
	rain.configure(1701, lamp.position)
	rain.set_rain_mode(true)
	if not rain.set_shelters(shelter_boxes):
		fail("Cannot configure visual shelters")
		return
	var profile: Dictionary = Look.resolve(catalog["project"], looks)
	Look.apply(rain, profile)
	var puddle_material: ShaderMaterial
	if not profile.is_empty():
		var puddle := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		var puddle_data: Dictionary = fixture["puddle"]
		plane.size = Vector2(puddle_data["size_m"][0], puddle_data["size_m"][1])
		puddle.mesh = plane
		puddle.position = vec(puddle_data["position_m"])
		puddle_material = ShaderMaterial.new()
		puddle_material.shader = load("res://lab/city_puddle.gdshader")
		puddle_material.set_shader_parameter("warm", vec(profile["puddle_warm"]))
		puddle_material.set_shader_parameter("cool", vec(profile["puddle_cool"]))
		puddle_material.set_shader_parameter("lamp_position", lamp.position)
		puddle_material.set_shader_parameter("phase_seconds", 0.0)
		puddle_material.set_shader_parameter("wetness", clampf(float(snapshots["road"]["surface_water_mm"]), 0.0, 1.0))
		puddle.material_override = puddle_material
		stage.add_child(puddle)
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.current = true
	DirAccess.make_dir_recursive_absolute(args[2])
	var images := {}
	for view: Dictionary in fixture["cameras"]:
		camera.position = vec(view["position_m"])
		camera.look_at(vec(view["target_m"]), Vector3.UP)
		camera.fov = float(view["fov_deg"])
		rain.set_volume_anchor(camera.position - camera.global_basis.z * 8.0)
		rain.advance(0.1, float(profile.get("visual_intensity", 0.8)), Vector3(0.35, 0, 0.12), 1.0)
		for i in 24:
			await process_frame
			await RenderingServer.frame_post_draw
		var path := args[2].path_join(str(view["id"]) + ".png")
		if vp.get_texture().get_image().save_png(path) != OK:
			fail("Cannot write capture")
			return
		images[view["id"]] = FileAccess.get_sha256(path)
		if not shelter_boxes.is_empty():
			rain.set_shelters([])
			for i in 12:
				await process_frame
				await RenderingServer.frame_post_draw
			var control_name := str(view["id"]) + "_without_shelter"
			var control_path := args[2].path_join(control_name + ".png")
			if vp.get_texture().get_image().save_png(control_path) != OK:
				fail("Cannot write shelter control")
				return
			images[control_name] = FileAccess.get_sha256(control_path)
			rain.set_shelters(shelter_boxes)
		if puddle_material != null and view == fixture["cameras"][0]:
			puddle_material.set_shader_parameter("wetness", clampf(float(dry_snapshot["surface_water_mm"]), 0.0, 1.0))
			for i in 12:
				await process_frame
				await RenderingServer.frame_post_draw
			var dry_path := args[2].path_join("puddle_dry.png")
			if vp.get_texture().get_image().save_png(dry_path) != OK:
				fail("Cannot write dry comparison")
				return
			images["puddle_dry"] = FileAccess.get_sha256(dry_path)
			puddle_material.set_shader_parameter("wetness", clampf(float(snapshots["road"]["surface_water_mm"]), 0.0, 1.0))
			puddle_material.set_shader_parameter("phase_seconds", 1.0)
			for i in 12:
				await process_frame
				await RenderingServer.frame_post_draw
			var phase_path := args[2].path_join("puddle_phase.png")
			if vp.get_texture().get_image().save_png(phase_path) != OK:
				fail("Cannot write phase comparison")
				return
			images["puddle_phase"] = FileAccess.get_sha256(phase_path)
			puddle_material.set_shader_parameter("phase_seconds", 0.0)
	var out := FileAccess.open(args[2].path_join("capture.json"), FileAccess.WRITE)
	out.store_string(JSON.stringify({"scope":"diagnostic_only", "project":catalog["project"], "profile":profile, "catalog_sha256":FileAccess.get_sha256(args[0]), "fixture_sha256":FileAccess.get_sha256(args[1]), "glb_sha256":FileAccess.get_sha256(glb), "renderer":RenderingServer.get_current_rendering_method(), "surfaces":snapshots, "shelter_count":shelter_boxes.size(), "dry_road":dry_snapshot, "images":images, "limitations":"shelters and representative patches supplied by the host; no product integration or device acceptance"}, "\t"))
	host.stop()
	quit(0)
