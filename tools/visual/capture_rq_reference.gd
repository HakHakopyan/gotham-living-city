extends SceneTree
# Diagnostic only: same prepared GLB in Mobile/Forward+, static surface bake A/B.
const ROOT = "res://assets/generated/rq_reference/"
var stage: Node3D
var vp: SubViewport
var env: Environment
var key: DirectionalLight3D
var entrance: SpotLight3D
var lamp: SpotLight3D
var camera: Camera3D
var probe: ReflectionProbe
var surfaces: Dictionary = {}
var maps: Dictionary = {}
var manifest: Dictionary
var out: String
var method: String
var frames: Dictionary = {}

func _initialize() -> void:
	call_deferred("_capture")

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]),float(v[2]),-float(v[1]))

func _spot(label: String, p: Vector3, target: Vector3, color: Color) -> SpotLight3D:
	var light := SpotLight3D.new()
	light.name = label
	stage.add_child(light)
	light.position = p
	light.look_at(target,Vector3.UP)
	light.light_color = color
	light.spot_range = 12.0
	light.spot_angle = 65.0
	light.spot_angle_attenuation = 1.0
	light.shadow_enabled = true
	return light

func _profile(mode: String) -> void:
	var p: Dictionary = manifest["profiles"][mode]
	env.background_color = Color(p["ambient"]).darkened(.4)
	env.ambient_light_color = Color(p["ambient"])
	env.ambient_light_energy = float(p["godot_ambient"])
	key.light_color = Color(p["key"])
	key.light_energy = float(p["godot_key"])
	entrance.light_energy = float(p["godot_entrance"])
	lamp.light_energy = float(p["godot_lamp"])

func _effects(ao: bool, indirect: bool, reflected: bool) -> void:
	for name: String in surfaces:
		var material: StandardMaterial3D = surfaces[name]
		material.ao_enabled = ao
		material.ao_on_uv2 = true
		material.ao_texture = maps[name]["ao"]
		material.ao_light_affect = 0.0
		material.emission_enabled = indirect
		material.emission_on_uv2 = true
		material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		material.emission = Color.WHITE
		material.emission_texture = maps[name]["indirect"]
		material.emission_energy_multiplier = 1.0
	if is_instance_valid(probe):
		stage.remove_child(probe)
		probe.free()
		probe = null
	if reflected:
		probe = ReflectionProbe.new()
		probe.position = Vector3(0,4,19)
		probe.size = Vector3(40,12,25)
		probe.max_distance = 55
		probe.update_mode = ReflectionProbe.UPDATE_ONCE
		probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		stage.add_child(probe)

func _frame(name: String, view: Dictionary) -> bool:
	camera.position = _vec(view["position"])
	camera.look_at(_vec(view["target"]),Vector3.UP)
	for i: int in range(24):
		await process_frame
		await RenderingServer.frame_post_draw
	var im := vp.get_texture().get_image()
	if im.is_empty() or im.save_png(out+"/"+name)!=OK:
		return false
	frames[name] = FileAccess.get_sha256(out+"/"+name)
	return true

func _capture() -> void:
	method = RenderingServer.get_current_rendering_method()
	if DisplayServer.get_name()=="headless" or method not in ["mobile","gl_compatibility","forward_plus"]:
		_fail("RQ capture requires real rendering device")
		return
	if method=="gl_compatibility":
		_fail("Compatibility renderer is not requested")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ROOT+"manifest.json"))
	if not parsed is Dictionary or parsed.get("scope")!="rq01_03_diagnostic_only":
		_fail("Missing RQ manifest")
		return
	manifest = parsed
	if FileAccess.get_sha256(ROOT+"reference.glb")!=manifest["shared_glb_sha256"]:
		_fail("Shared GLB hash mismatch")
		return
	var packed := load(ROOT+"reference.glb") as PackedScene
	if packed==null:
		_fail("Missing shared GLB import")
		return
	vp=SubViewport.new()
	vp.size=Vector2i(960,720)
	vp.own_world_3d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	stage=Node3D.new()
	vp.add_child(stage)
	var asset:=packed.instantiate() as Node3D
	stage.add_child(asset)
	for name: String in ["RQ_Road","RQ_Sidewalk"]:
		var mesh:=asset.find_child(name,true,false) as MeshInstance3D
		if mesh==null or mesh.mesh==null or not mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV2] is PackedVector2Array:
			_fail("Missing baked UV2 surface "+name)
			return
		var m:=mesh.get_active_material(0) as StandardMaterial3D
		if m==null:
			_fail("Missing shared PBR material")
			return
		var clone:=m.duplicate() as StandardMaterial3D
		mesh.material_override=clone
		surfaces[name]=clone
		maps[name]={}
		for kind: String in ["ao","indirect"]:
			var spec: Dictionary=manifest["maps"][name][kind]
			var path: String=ROOT+String(spec["file"])
			if FileAccess.get_sha256(path)!=spec["sha256"]:
				_fail("Surface map hash mismatch")
				return
			var im:=Image.load_from_file(path)
			if im==null or im.is_empty():
				_fail("Missing baked surface map")
				return
			im.generate_mipmaps()
			maps[name][kind]=ImageTexture.create_from_image(im)
	env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution=0.0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=1.0
	env.fog_enabled=false
	var world:=WorldEnvironment.new()
	world.environment=env
	stage.add_child(world)
	key=DirectionalLight3D.new()
	stage.add_child(key)
	key.position=_vec([-12,-25,35])
	key.look_at(Vector3.ZERO,Vector3.UP)
	key.shadow_enabled=true
	key.directional_shadow_max_distance=70
	entrance=_spot("EntrancePractical",_vec([0,-13.6,3.55]),_vec([0,-15.0,.5]),Color("#ffd2a0"))
	lamp=_spot("StreetPractical",_vec([10,-15,4.35]),_vec([10,-16,0]),Color("#ffce99"))
	camera=Camera3D.new()
	stage.add_child(camera)
	camera.fov=float(manifest["fov_vertical"])
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.near=.1
	camera.far=150
	camera.current=true
	out=ProjectSettings.globalize_path("res://build/rq-godot-"+method)
	if DirAccess.make_dir_recursive_absolute(out)!=OK:
		_fail("Cannot create output")
		return
	var views: Array=manifest["views"]
	_profile("night")
	var cases: Array=[
		["baseline",false,false,false],
		["ao",true,false,false],
		["indirect",false,true,false],
		["reflections",false,false,true],
		["all",true,true,true],
		["all_repeat",true,true,true]]
	for c: Array in cases:
		_effects(c[1],c[2],c[3])
		if not await _frame("night_street_"+String(c[0])+".png",views[0]):
			_fail("Missing comparison frame")
			return
	if not await _frame("night_diagonal_all.png",views[1]):
		_fail("Missing second view")
		return
	# Night indirect map is NEVER reused for daylight.
	_profile("day")
	_effects(true,false,true)
	for view: Dictionary in views:
		if not await _frame("day_"+String(view["id"])+".png",view):
			_fail("Missing day frame")
			return
	var info: Dictionary={"scope":"rq01_03_diagnostic_only","shared_glb_sha256":manifest["shared_glb_sha256"],"manifest_sha256":FileAccess.get_sha256(ROOT+"manifest.json"),"renderer":method,"driver":RenderingServer.get_current_rendering_driver_name(),"gpu":RenderingServer.get_video_adapter_name(),"engine":Engine.get_version_info(),"frames":frames,"cases":cases,"indirect":"Fixed-night diffuse surface texture; not full GI","resolution":[960,720]}
	var f:=FileAccess.open(out+"/metadata.json",FileAccess.WRITE)
	if f==null:
		_fail("Missing metadata")
		return
	f.store_string(JSON.stringify(info,"\t"))
	f.close()
	quit(0)
