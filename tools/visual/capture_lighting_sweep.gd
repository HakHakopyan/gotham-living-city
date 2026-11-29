extends SceneTree
# Diagnostic light sweep: unchanged sample GLB, no material edits.
const HeroMaterials = preload("res://city/hero_materials.gd")
const FACTORS: Array[float] = [0.0,0.2,0.35,0.5,0.7,1.0]
const CHANNELS: Array[String] = ["ambient","key","fill"]
const FRAMES: int = 12

func _initialize() -> void:
	call_deferred("_run")

func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]),float(v[2]),-float(v[1]))

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _run() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="mobile":
		_fail("Lighting sweep requires Mobile rendering")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/generated/material_lab/manifest.json"))
	if not parsed is Dictionary:
		_fail("Missing lab manifest")
		return
	var manifest: Dictionary = parsed
	var spec: Dictionary = manifest["spec"]
	var packed := load("res://assets/generated/material_lab/lab.glb") as PackedScene
	if packed == null:
		_fail("Missing lab GLB")
		return
	var vp := SubViewport.new()
	vp.size = Vector2i(int(spec["resolution"][0]),int(spec["resolution"][1]))
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	root.add_child(vp)
	var stage := Node3D.new()
	vp.add_child(stage)
	var samples := packed.instantiate() as Node3D
	stage.add_child(samples)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#7e8388")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution = 0.0
	env.ambient_light_color = Color("#a0a0a0")
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	var key := DirectionalLight3D.new()
	stage.add_child(key)
	key.position = _vec(spec["light_vectors"]["key"])
	key.look_at(Vector3.ZERO,Vector3.UP)
	var fill := DirectionalLight3D.new()
	stage.add_child(fill)
	fill.position = _vec(spec["light_vectors"]["fill"])
	fill.look_at(Vector3.ZERO,Vector3.UP)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.size = float(spec["camera"]["width"])
	stage.add_child(camera)
	camera.position = _vec(spec["camera"]["position"])
	camera.look_at(_vec(spec["camera"]["target"]),Vector3.UP)
	camera.current = true
	# Disable only emissive contribution; keep imported surface properties unchanged.
	for sample: Dictionary in manifest["samples"]:
		for kind: String in ["sphere","plate"]:
			var mesh := samples.find_child(String(sample[kind]),true,false) as MeshInstance3D
			if mesh == null:
				_fail("Missing sample")
				return
			var mat := mesh.get_active_material(0).duplicate() as StandardMaterial3D
			mat.emission_enabled = false
			mesh.material_override = mat
	var folder := ProjectSettings.globalize_path("res://build/lighting-sweep")
	DirAccess.make_dir_recursive_absolute(folder)
	var files: Array[Dictionary] = []
	for channel: String in ["ambient","key","fill","combined"]:
		for factor: float in FACTORS:
			env.ambient_light_energy = 0.42*factor if channel=="ambient" or channel=="combined" else 0.0
			key.light_energy = 1.6*factor if channel=="key" or channel=="combined" else 0.0
			fill.light_energy = 0.55*factor if channel=="fill" or channel=="combined" else 0.0
			for i: int in range(FRAMES):
				await process_frame
				await RenderingServer.frame_post_draw
			var image := vp.get_texture().get_image()
			var name: String = "%s_%03d.png" % [channel,roundi(factor*100)]
			if image.is_empty() or image.save_png(folder+"/"+name)!=OK:
				_fail("Failed sweep frame "+name)
				return
			files.append({"name":name,"channel":channel,"factor":factor,"ambient":env.ambient_light_energy,"key":key.light_energy,"fill":fill.light_energy})
	var file := FileAccess.open(folder+"/metadata.json",FileAccess.WRITE)
	if file == null:
		_fail("Failed writing sweep metadata")
		return
	file.store_string(JSON.stringify({"schema":1,"spec":spec,"samples":manifest["samples"],"glb_sha256":manifest["glb_sha256"],"catalog_sha256":manifest["catalog_sha256"],"spec_sha256":manifest["spec_sha256"],"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"gpu":RenderingServer.get_video_adapter_name(),"gpu_api":RenderingServer.get_video_adapter_api_version(),"engine":Engine.get_version_info(),"frames":files}, "\t"))
	file.close()
	quit(0)
