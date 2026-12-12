extends SceneTree
# Diagnostic, fixed geometry and light for clean/aged comparison. Uses the same
# prepared GLB exporter and shared baked texture shader as other art assets.
const SHADER = preload("res://shaders/stylized_noir.gdshader")
const BASE = "res://build/author-v2"
const OUTPUT = BASE+"/frames"
var window_context: Node3D
var stage: Node3D
var vp: SubViewport
var env: Environment
var key: DirectionalLight3D
var lamp: SpotLight3D
var camera: Camera3D
var models: Dictionary = {}
var modes: Dictionary = {}
var frames: Dictionary = {}

func _initialize() -> void:
	call_deferred("_capture")

func _fail(msg: String) -> void:
	push_error("Author v2: "+msg)
	quit(1)

func _tex(path: String) -> ImageTexture:
	var im := Image.load_from_file(ProjectSettings.globalize_path(path))
	if im == null or im.is_empty():
		return null
	# Face atlases have base-level gutters; diagnostic deliberately avoids mips.
	return ImageTexture.create_from_image(im)

func _materials(variant: String, folder: String = BASE+"/baked") -> Dictionary:
	var albedo := _tex(folder+"/"+variant+"/albedo.png")
	var normal := _tex(folder+"/"+variant+"/normal.png")
	var orm := _tex(folder+"/"+variant+"/orm.png")
	if albedo == null or normal == null or orm == null:
		return {}
	var pbr := StandardMaterial3D.new()
	pbr.albedo_texture = albedo
	pbr.normal_enabled = true
	pbr.normal_texture = normal
	pbr.normal_scale = 0.7
	pbr.roughness = 1.0
	pbr.roughness_texture = orm
	pbr.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	pbr.metallic = 1.0
	pbr.metallic_texture = orm
	pbr.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	pbr.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	var noir := ShaderMaterial.new()
	noir.shader = SHADER
	noir.set_shader_parameter("use_baked_maps",true)
	noir.set_shader_parameter("baked_albedo",albedo)
	noir.set_shader_parameter("baked_normal",normal)
	noir.set_shader_parameter("baked_orm",orm)
	noir.set_shader_parameter("stylize_light",0.85)
	noir.set_shader_parameter("shadow_tint",Color("#8094C2"))
	return {"pbr":pbr,"noir":noir}

func _bind(node: Node,mat: Material) -> int:
	var count: int = 0
	if node is MeshInstance3D:
		node.material_override = mat
		count += 1
	for child: Node in node.get_children():
		count += _bind(child,mat)
	return count

func _box(p: Vector3,size: Vector3,color: Color) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.91
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = mat
	stage.add_child(n)
	n.position = p

func _profile(dusk: bool) -> void:
	env.background_color = Color("#57627C") if dusk else Color("#9BA9BA")
	env.ambient_light_color = Color("#8C9EC6") if dusk else Color("#D5DFEC")
	env.ambient_light_energy = 0.52 if dusk else 0.78
	key.light_color = Color("#A5BAE5") if dusk else Color("#FFF0D7")
	key.light_energy = 0.52 if dusk else 1.12
	lamp.light_energy = 2.8 if dusk else 0.0

func _frame(name: String,detail: bool) -> bool:
	if detail:
		camera.position = Vector3(1.05,1.48,2.1)
		camera.look_at(Vector3(0,1.13,-0.43),Vector3.UP)
		camera.fov = 43.0
	else:
		camera.position = Vector3(2.1,2.0,6.6)
		camera.look_at(Vector3(0,1.94,-0.1),Vector3.UP)
		camera.fov = 48.0
	for i: int in range(18):
		await process_frame
		await RenderingServer.frame_post_draw
	var im := vp.get_texture().get_image()
	var path: String = OUTPUT+"/"+name+".png"
	if im.is_empty() or im.save_png(path)!=OK:
		return false
	frames[name+".png"] = FileAccess.get_sha256(path)
	return true

func _context_frame(name: String, detail: bool) -> bool:
	if detail:
		camera.position = Vector3(3.55,3.2,4.5)
		camera.look_at(Vector3(3.5,2.55,-0.1),Vector3.UP)
		camera.fov = 43.0
	else:
		camera.position = Vector3(6.7,3.0,12.5)
		camera.look_at(Vector3(0,2.15,0),Vector3.UP)
		camera.fov = 54.0
	for i: int in range(18):
		await process_frame
		await RenderingServer.frame_post_draw
	var im := vp.get_texture().get_image()
	var path: String = OUTPUT+"/"+name+".png"
	if im.is_empty() or im.save_png(path)!=OK:
		return false
	frames[name+".png"] = FileAccess.get_sha256(path)
	return true

func _library_context() -> bool:
	for k: String in models:
		models[k].visible = false
	# Remove the earlier neutral comparison surround, but retain world, camera
	# and lights. Context panels are framing, not new library assets.
	for child: Node in stage.get_children():
		if child is MeshInstance3D:
			child.queue_free()
	await process_frame
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(BASE+"/context.glb",state)!=OK:
		return false
	window_context = doc.generate_scene(state) as Node3D
	if window_context == null:
		return false
	stage.add_child(window_context)
	# Exact prepared assembly: use embedded PBR maps. No remapping or rebake.
	# Front face is at positive Godot Z. Backing lies behind the recesses.
	_box(Vector3(0,-0.16,1.5),Vector3(24,0.28,12),Color("#565E63"))
	_box(Vector3(0,2.35,-0.96),Vector3(11,4.7,0.10),Color("#15252E"))
	_box(Vector3(0,4.42,-0.20),Vector3(11,0.84,0.75),Color("#52666C"))
	for x: float in [-5.0,5.0]:
		_box(Vector3(x,2,-0.20),Vector3(0.8,4,0.75),Color("#52666C"))
	for x: float in [-2.08,2.08]:
		_box(Vector3(x,2,-0.20),Vector3(1.02,4,0.75),Color("#52666C"))
	for x: float in [-3.6,3.6]:
		_box(Vector3(x,0.60,-0.20),Vector3(2.2,1.2,0.75),Color("#52666C"))
		_box(Vector3(x,3.85,-0.20),Vector3(2.2,0.3,0.75),Color("#52666C"))
	for dusk: bool in [false,true]:
		_profile(dusk)
		for detail: bool in [false,true]:
			if not await _context_frame(("dusk" if dusk else "day")+"_context_"+("window" if detail else "facade"),detail):
				return false
	return true

func _capture() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="mobile":
		_fail("Mobile graphics device required")
		return
	vp = SubViewport.new()
	vp.size = Vector2i(960,720)
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_2X
	root.add_child(vp)
	stage = Node3D.new()
	vp.add_child(stage)
	for variant: String in ["clean","aged"]:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(BASE+"/"+variant+".glb",state)!=OK:
			_fail("cannot read prepared GLB "+variant)
			return
		var node := doc.generate_scene(state) as Node3D
		if node == null:
			_fail("cannot instantiate "+variant)
			return
		var mats: Dictionary = _materials(variant)
		if mats.is_empty():
			_fail("missing exact baked maps")
			return
		stage.add_child(node)
		node.visible = false
		if _bind(node,mats["pbr"])<=0:
			_fail("empty model")
			return
		models[variant] = node
		modes[variant] = mats
	# Fixed neutral setting around the reusable entrance, not a city expansion.
	_box(Vector3(0,-0.16,1.5),Vector3(18,0.28,12),Color("#676673"))
	_box(Vector3(-2.95,2,-0.20),Vector3(2.8,4,0.75),Color("#696572"))
	_box(Vector3(2.95,2,-0.20),Vector3(2.8,4,0.75),Color("#696572"))
	_box(Vector3(0,4.4,-0.20),Vector3(8.7,0.8,0.75),Color("#696572"))
	_box(Vector3(0,2,-0.92),Vector3(3.12,4,0.10),Color("#252D3A"))
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	key = DirectionalLight3D.new()
	stage.add_child(key)
	key.rotation_degrees = Vector3(-42,-32,0)
	key.shadow_enabled = true
	key.directional_shadow_max_distance = 15.0
	lamp = SpotLight3D.new()
	stage.add_child(lamp)
	lamp.position = Vector3(0,4.4,1.4)
	lamp.look_at(Vector3(0,1.3,-0.2),Vector3.UP)
	lamp.light_color = Color("#F4C184")
	lamp.spot_range = 9.0
	lamp.spot_angle = 48.0
	lamp.shadow_enabled = true
	camera = Camera3D.new()
	stage.add_child(camera)
	camera.near = 0.05
	camera.far = 50.0
	camera.current = true
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT))!=OK:
		_fail("output path")
		return
	for profile: String in ["day","dusk"]:
		_profile(profile=="dusk")
		var render_modes: Array = ["noir"] if profile=="dusk" else ["pbr","noir"]
		for mode: String in render_modes:
			for variant: String in ["clean","aged"]:
				for k: String in models:
					models[k].visible = k==variant
				_bind(models[variant],modes[variant][mode])
				for view: String in ["entry","detail"]:
					if not await _frame(profile+"_"+mode+"_"+variant+"_"+view,view=="detail"):
						_fail("capture failed")
						return
	if FileAccess.file_exists(BASE+"/context.glb"):
		if not await _library_context():
			_fail("library context capture failed")
			return
	var f := FileAccess.open(OUTPUT+"/metadata.json",FileAccess.WRITE)
	if f == null:
		_fail("missing metadata")
		return
	f.store_string(JSON.stringify({"schema":1,"scope":"author_v2_diagnostic","renderer":RenderingServer.get_current_rendering_method(),"gpu":RenderingServer.get_video_adapter_name(),"engine":Engine.get_version_info(),"resolution":[960,720],"clean_glb_sha256":FileAccess.get_sha256(BASE+"/clean.glb"),"aged_glb_sha256":FileAccess.get_sha256(BASE+"/aged.glb"),"frames":frames,"context_glb_sha256":FileAccess.get_sha256(BASE+"/context.glb") if FileAccess.file_exists(BASE+"/context.glb") else "","note":"Fixed same geometry and lights; baked surface comparison, not device performance or approved art."},"\t"))
	f.close()
	quit(0)
