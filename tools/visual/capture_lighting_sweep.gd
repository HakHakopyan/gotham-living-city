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
	var profile: String = OS.get_environment("GOTHAM_LIGHTING_PROFILE")
	if profile.is_empty():
		profile = "neutral"
	if profile not in ["neutral","warm","night"] or not spec["profiles"].has(profile):
		_fail("Unknown lighting profile "+profile)
		return
	var p: Dictionary = spec["profiles"][profile]
	var catalog_path: String = OS.get_environment("GOTHAM_MATERIAL_CATALOG")
	var catalog: Dictionary = HeroMaterials.read_catalog() if catalog_path.is_empty() else HeroMaterials.read_catalog(catalog_path)
	if catalog.is_empty():
		_fail("Missing material catalog")
		return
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
	env.background_color = Color(String(p["background"]))
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution = 0.0
	env.ambient_light_color = Color(String(p["ambient"]))
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	var key := DirectionalLight3D.new()
	stage.add_child(key)
	key.position = _vec(spec["light_vectors"]["key"])
	key.look_at(Vector3.ZERO,Vector3.UP)
	key.light_color = Color(String(p["key"]))
	var fill := DirectionalLight3D.new()
	stage.add_child(fill)
	fill.position = _vec(spec["light_vectors"]["fill"])
	fill.look_at(Vector3.ZERO,Vector3.UP)
	fill.light_color = Color(String(p["fill"]))
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.size = float(spec["camera"]["width"])
	stage.add_child(camera)
	camera.position = _vec(spec["camera"]["position"])
	camera.look_at(_vec(spec["camera"]["target"]),Vector3.UP)
	camera.near = 0.1
	camera.far = 100.0
	camera.current = true
	# Preserve profile emission exactly; fit only non-emissive materials.
	for sample: Dictionary in manifest["samples"]:
		for kind: String in ["sphere","plate"]:
			var mesh := samples.find_child(String(sample[kind]),true,false) as MeshInstance3D
			if mesh == null:
				_fail("Missing sample")
				return
			var original := mesh.get_active_material(0) as StandardMaterial3D
			if original == null:
				_fail("Missing sample material")
				return
			var mat := original.duplicate() as StandardMaterial3D
			var definition: Dictionary = catalog["materials"][sample["id"]]
			var strength: float = float(definition["emission_strength"])
			mat.emission_enabled = strength>0.0 and float(p["emission_scale"])>0.0
			mat.emission = Color(String(definition["emission_color"]))
			mat.emission_energy_multiplier = strength*float(p["emission_scale"])
			mesh.material_override = mat
	var candidate_path: String = OS.get_environment("GOTHAM_LIGHTING_CANDIDATE")
	var candidate: Dictionary = {}
	var candidate_sha256: String = ""
	if not candidate_path.is_empty():
		var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(candidate_path))
		if not raw is Dictionary:
			_fail("Invalid lighting candidate")
			return
		candidate = raw
		candidate_sha256 = FileAccess.get_sha256(candidate_path)
		if candidate_sha256.length()!=64 or String(candidate.get("policy_sha256","")).length()!=64:
			_fail("Missing candidate or policy identity")
			return
		if candidate.get("profile","")!=profile or candidate.get("schema",0)!=2:
			_fail("Candidate lighting profile mismatch")
			return
		for field: String in ["glb_sha256","catalog_sha256","spec_sha256"]:
			if candidate.get(field,"")!=manifest[field]:
				_fail("Candidate evidence mismatch "+field)
				return
		for ch: String in CHANNELS:
			if not FACTORS.has(float(candidate["factors"].get(ch,-1.0))):
				_fail("Invalid candidate factor")
				return
	var folder := ProjectSettings.globalize_path("res://build/lighting-sweep" if candidate.is_empty() else "res://build/lighting-actual")
	DirAccess.make_dir_recursive_absolute(folder)
	var files: Array[Dictionary] = []
	var modes: Array[String] = ["ambient","key","fill","combined"]
	if not candidate.is_empty():
		modes.assign(["candidate"])
	for channel: String in modes:
		var sweep_factors: Array[float] = []
		sweep_factors.assign(FACTORS)
		if not candidate.is_empty():
			sweep_factors.assign([1.0])
		for factor: float in sweep_factors:
			env.ambient_light_energy = float(p["ambient_energy"])*factor if channel=="ambient" or channel=="combined" else 0.0
			key.light_energy = float(p["key_energy"])*factor if channel=="key" or channel=="combined" else 0.0
			fill.light_energy = float(p["fill_energy"])*factor if channel=="fill" or channel=="combined" else 0.0
			if channel=="candidate":
				env.ambient_light_energy = float(p["ambient_energy"])*float(candidate["factors"]["ambient"])
				key.light_energy = float(p["key_energy"])*float(candidate["factors"]["key"])
				fill.light_energy = float(p["fill_energy"])*float(candidate["factors"]["fill"])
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
	file.store_string(JSON.stringify({"schema":2,"profile":profile,"candidate_sha256":candidate_sha256,"profile_settings":p,"spec":spec,"samples":manifest["samples"],"glb_sha256":manifest["glb_sha256"],"catalog_sha256":manifest["catalog_sha256"],"spec_sha256":manifest["spec_sha256"],"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"gpu":RenderingServer.get_video_adapter_name(),"gpu_api":RenderingServer.get_video_adapter_api_version(),"engine":Engine.get_version_info(),"frames":files}, "\t"))
	file.close()
	quit(0)
