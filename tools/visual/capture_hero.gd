extends SceneTree
# Real Mobile/Vulkan rendering under Xvfb; no dummy renderer.
const SIZE := Vector2i(720, 960)
const WARMUP_FRAMES := 24
const STABILITY_LIMIT := 0.5
const PBR = preload("res://city/pbr_materials.gd")
const HeroMaterials = preload("res://city/hero_materials.gd")

func _initialize() -> void:
	call_deferred("_capture")

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _vec(values: Array) -> Vector3:
	# Blender Z-up to glTF/Godot Y-up.
	return Vector3(float(values[0]), float(values[2]), -float(values[1]))

func _frame_difference(a: Image, b: Image) -> float:
	var aa := a.duplicate() as Image
	var bb := b.duplicate() as Image
	aa.resize(90,120,Image.INTERPOLATE_BILINEAR)
	bb.resize(90,120,Image.INTERPOLATE_BILINEAR)
	aa.convert(Image.FORMAT_RGB8)
	bb.convert(Image.FORMAT_RGB8)
	var x: PackedByteArray = aa.get_data()
	var y: PackedByteArray = bb.get_data()
	var total: float = 0.0
	for i: int in range(x.size()):
		total += absf(float(x[i])-float(y[i]))
	return total/float(x.size())

func _apply_lighting(day: bool, env: Environment, moon: DirectionalLight3D, fill: OmniLight3D, rim: DirectionalLight3D, glazing: Dictionary) -> Dictionary:
	env.background_color = Color("#778b9c") if day else Color("#182538")
	env.ambient_light_color = Color("#a5bacd") if day else Color("#637d9d")
	env.ambient_light_energy = 0.65 if day else 0.36
	moon.light_color = Color("#fff1da") if day else Color("#a6c5ff")
	moon.light_energy = 1.1 if day else 0.52
	fill.light_energy = 0.0 if day else 2.0
	rim.light_color = Color("#bdc9d8") if day else Color("#789dff")
	rim.light_energy = 0.24 if day else 0.15
	HeroMaterials.set_daylight(glazing,1.0 if day else 0.0)
	return {"ambient_energy":env.ambient_light_energy,"ambient_color":env.ambient_light_color.to_html(),"key_energy":moon.light_energy,"key_color":moon.light_color.to_html(),"fill_energy":fill.light_energy,"rim_energy":rim.light_energy,"exposure":env.tonemap_exposure,"background":env.background_color.to_html()}

func _capture() -> void:
	if DisplayServer.get_name() == "headless":
		_fail("Capture requires a real rendering device")
		return
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://assets/generated/manifest.json"))
	if not manifest is Dictionary or not manifest.has("views"):
		_fail("Missing shared camera manifest")
		return
	var packed := load("res://assets/generated/old_01.glb") as PackedScene
	if packed == null:
		_fail("Missing imported hero asset")
		return
	var viewport := SubViewport.new()
	viewport.size = SIZE
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.scaling_3d_scale = 1.0
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var stage := Node3D.new()
	viewport.add_child(stage)
	var building := packed.instantiate() as Node3D
	stage.add_child(building)
	var glazing: Dictionary = HeroMaterials.bind(building)
	if glazing.size()!=3:
		_fail("Incomplete hero glazing")
		return
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.tonemap_white = 1.0
	env.ambient_light_sky_contribution = 0.0
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(150,150)
	ground.mesh = plane
	ground.material_override = HeroMaterials.reference_ground()
	if ground.material_override == null:
		_fail("Missing reference ground material")
		return
	stage.add_child(ground)
	var moon := DirectionalLight3D.new()
	moon.shadow_enabled = true
	moon.rotation_degrees = Vector3(-48,-35,0)
	stage.add_child(moon)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-10,8,19)
	fill.omni_range = 40
	fill.light_color = Color("#ffc18c")
	stage.add_child(fill)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-30,145,0)
	stage.add_child(rim)
	var camera := Camera3D.new()
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = float(manifest["vertical_fov_degrees"])
	camera.near = 0.1
	camera.far = 220
	stage.add_child(camera)
	camera.current = true
	var out: String = ProjectSettings.globalize_path("res://build/godot-review")
	DirAccess.make_dir_recursive_absolute(out)
	var info: Dictionary = {"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"engine":Engine.get_version_info(),"resolution":[720,960],"views":manifest["views"],"vertical_fov_degrees":camera.fov,"asset_sha256":manifest["glb_sha256"],"note":"Isolated hero scene; software Vulkan CI, not Android GPU. Lighting approximates offline rig; not equivalent GI.","tonemap":"filmic"}
	info["gpu_name"] = RenderingServer.get_video_adapter_name()
	info["gpu_api"] = RenderingServer.get_video_adapter_api_version()
	info["warmup_frames"] = WARMUP_FRAMES
	info["stability_limit_rgb_255"] = STABILITY_LIMIT
	var stability: Dictionary = {}
	var settings: Dictionary = {}
	for mode: String in ["night","day"]:
		var day: bool = mode == "day"
		settings[mode] = _apply_lighting(day, env, moon, fill, rim, glazing)
		var views: Array = manifest["views"]
		for i: int in range(views.size()):
			camera.position = _vec(views[i]["position"])
			camera.look_at(_vec(views[i]["target"]),Vector3.UP)
			for frame: int in range(WARMUP_FRAMES):
				await process_frame
				await RenderingServer.frame_post_draw
			var im := viewport.get_texture().get_image()
			if im.is_empty():
				_fail("Empty render")
				return
			for frame: int in range(4):
				await process_frame
				await RenderingServer.frame_post_draw
			var second := viewport.get_texture().get_image()
			if second.is_empty():
				_fail("Empty repeat frame")
				return
			var difference: float = _frame_difference(im,second)
			var suffix: String = "" if i==0 else "_"+str(i+1)
			stability[mode+suffix] = difference
			if difference > STABILITY_LIMIT:
				_fail("Unstable frame "+mode+suffix+": "+str(difference))
				return
			if second.save_png(out+"/"+mode+suffix+".png") != OK:
				_fail("Failed writing screenshot")
				return
	# Diagnostic only, after all six unchanged official captures. ABBA
	# repeats at each camera distinguish light response from warmup/order noise.
	# Nothing is promoted to runtime or the existing baseline.
	_apply_lighting(false, env, moon, fill, rim, glazing)
	var ab_base: float = moon.light_energy
	var ab_candidate: float = ab_base * 1.5
	var ab_order: Array[String] = ["a1", "b1", "b2", "a2"]
	var ab_stability: Dictionary = {}
	var ab_views: Array = manifest["views"]
	for i: int in range(ab_views.size()):
		camera.position = _vec(ab_views[i]["position"])
		camera.look_at(_vec(ab_views[i]["target"]), Vector3.UP)
		for sample: String in ab_order:
			moon.light_energy = ab_candidate if sample.begins_with("b") else ab_base
			for frame: int in range(WARMUP_FRAMES):
				await process_frame
				await RenderingServer.frame_post_draw
			var ab_first := viewport.get_texture().get_image()
			if ab_first.is_empty():
				_fail("Empty A/B render")
				return
			for frame: int in range(4):
				await process_frame
				await RenderingServer.frame_post_draw
			var ab_second := viewport.get_texture().get_image()
			if ab_second.is_empty():
				_fail("Empty repeat A/B render")
				return
			var ab_name: String = "ab_night_%d_%s" % [i+1, sample]
			var ab_diff: float = _frame_difference(ab_first, ab_second)
			ab_stability[ab_name] = ab_diff
			if ab_diff > STABILITY_LIMIT:
				_fail("Unstable A/B capture "+ab_name+": "+str(ab_diff))
				return
			if ab_second.save_png(out+"/"+ab_name+".png") != OK:
				_fail("Failed writing A/B capture "+ab_name)
				return
	info["hero_lighting_ab"] = {"schema":1,"variable":"night.key_energy","order":ab_order,"baseline_key_energy":ab_base,"candidate_key_energy":ab_candidate,"within_capture_stability":ab_stability}
	info["lighting"] = settings
	info["within_run_stability"] = stability
	var meta := FileAccess.open(out+"/metadata.json",FileAccess.WRITE)
	meta.store_string(JSON.stringify(info,"\t"))
	meta.close()
	quit(0)
