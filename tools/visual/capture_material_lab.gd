extends SceneTree
# Compare the actual imported sample GLB with its Blender reference, not a mock material.
const WARMUP: int = 24
const HeroMaterials = preload("res://city/hero_materials.gd")

func _initialize() -> void:
	call_deferred("_capture")

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _vec(values: Array) -> Vector3:
	return Vector3(float(values[0]),float(values[2]),-float(values[1]))

func _capture() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="mobile":
		_fail("Material Lab requires the Mobile rendering device")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/generated/material_lab/manifest.json"))
	if not parsed is Dictionary:
		_fail("Missing lab manifest")
		return
	var manifest: Dictionary = parsed
	var spec: Dictionary = manifest["spec"]
	var catalog_path: String = OS.get_environment("GOTHAM_MATERIAL_CATALOG")
	var catalog: Dictionary = HeroMaterials.read_catalog() if catalog_path.is_empty() else HeroMaterials.read_catalog(catalog_path)
	if catalog.is_empty():
		_fail("Missing canonical catalog")
		return
	var packed := load("res://assets/generated/material_lab/lab.glb") as PackedScene
	if packed == null:
		_fail("Missing imported material samples")
		return
	var viewport := SubViewport.new()
	viewport.size = Vector2i(int(spec["resolution"][0]),int(spec["resolution"][1]))
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.scaling_3d_scale = 1.0
	root.add_child(viewport)
	var stage := Node3D.new()
	viewport.add_child(stage)
	var samples := packed.instantiate() as Node3D
	stage.add_child(samples)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution = 0.0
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
	camera.near = 0.1
	camera.far = 100.0
	stage.add_child(camera)
	camera.position = _vec(spec["camera"]["position"])
	camera.look_at(_vec(spec["camera"]["target"]),Vector3.UP)
	camera.current = true
	var mats: Dictionary = {}
	for sample: Dictionary in manifest["samples"]:
		var id: String = sample["id"]
		for kind: String in ["sphere","plate"]:
			var mesh := samples.find_child(String(sample[kind]),true,false) as MeshInstance3D
			if mesh == null:
				_fail("Missing sample "+id+"/"+kind)
				return
			var original := mesh.get_active_material(0) as StandardMaterial3D
			if original == null:
				_fail("Missing material "+id)
				return
			if not mats.has(id):
				mats[id] = original.duplicate() as StandardMaterial3D
			mesh.material_override = mats[id]
	var output: String = ProjectSettings.globalize_path("res://build/material-lab-godot")
	DirAccess.make_dir_recursive_absolute(output)
	for mode: String in spec["profiles"].keys():
		var p: Dictionary = spec["profiles"][mode]
		env.background_color = Color(String(p["background"]))
		env.ambient_light_color = Color(String(p["ambient"]))
		env.ambient_light_energy = float(p["ambient_energy"])
		key.light_color = Color(String(p["key"]))
		key.light_energy = float(p["key_energy"])
		fill.light_color = Color(String(p["fill"]))
		fill.light_energy = float(p["fill_energy"])
		for id: String in mats.keys():
			var m: StandardMaterial3D = mats[id]
			var definition: Dictionary = catalog["materials"][id]
			var strength: float = float(definition["emission_strength"])
			m.emission_enabled = strength>0.0
			m.emission = Color(String(definition["emission_color"]))
			m.emission_energy_multiplier = strength*float(p["emission_scale"])
		for frame: int in range(WARMUP):
			await process_frame
			await RenderingServer.frame_post_draw
		var im := viewport.get_texture().get_image()
		if im.is_empty() or im.save_png(output+"/"+mode+".png")!=OK:
			_fail("Missing lab frame "+mode)
			return
	var meta: Dictionary = {"schema":1,"spec":spec,"spec_sha256":manifest["spec_sha256"],"catalog_sha256":manifest["catalog_sha256"],"material_studio_sha256":manifest["material_studio_sha256"],"glb_sha256":manifest["glb_sha256"],"samples":manifest["samples"],"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"gpu":RenderingServer.get_video_adapter_name(),"gpu_api":RenderingServer.get_video_adapter_api_version(),"engine":Engine.get_version_info(),"tonemap":"Linear","warmup":WARMUP}
	var file := FileAccess.open(output+"/metadata.json",FileAccess.WRITE)
	if file == null:
		_fail("Cannot write lab metadata")
		return
	file.store_string(JSON.stringify(meta,"\t"))
	file.close()
	quit(0)
