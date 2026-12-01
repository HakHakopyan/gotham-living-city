extends SceneTree
# Diagnostic capture of Go-produced meshes. No production placement or
# second building generator. Input paths are supplied by the caller.
const SHADER = preload("res://shaders/stylized_noir.gdshader")
const Clock = preload("res://engine/lighting/day_cycle.gd")
var vp: SubViewport
var stage: Node3D
var env: Environment
var sun: DirectionalLight3D
var camera: Camera3D
var lamps: Array[OmniLight3D] = []
var road: ShaderMaterial
var materials: Dictionary = {}
var meshes: Array[MeshInstance3D] = []
var frames: Dictionary = {}
var geometry: Dictionary = {}
var entity_counts: Dictionary = {}

func _initialize() -> void:
	call_deferred("_capture")

func _fail(msg: String) -> void:
	push_error("Street capture: "+msg)
	quit(1)

func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))

func _mat(c: Color, kind: int, rough: float, metal: float = 0.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("base_tint",c)
	m.set_shader_parameter("surface_kind",kind)
	m.set_shader_parameter("roughness_value",rough)
	m.set_shader_parameter("metal_value",metal)
	return m

func _box(p: Vector3, size: Vector3, mat: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = mat
	stage.add_child(n)
	n.position = p
	meshes.append(n)

func _bind(n: Node) -> bool:
	if n is MeshInstance3D:
		var mesh_node := n as MeshInstance3D
		for i: int in range(mesh_node.mesh.get_surface_count()):
			var mat := mesh_node.mesh.surface_get_material(i)
			if mat == null or not materials.has(mat.resource_name):
				return false
			mesh_node.set_surface_override_material(i,materials[mat.resource_name])
		meshes.append(mesh_node)
	for child: Node in n.get_children():
		if not _bind(child):
			return false
	return true

func _signature() -> String:
	var data: Array = []
	for n: MeshInstance3D in meshes:
		data.append([str(n.get_path()),str(n.global_transform),str(n.get_aabb())])
	return JSON.stringify(data).sha256_text()

func _conditions(hour: float, wet: float) -> void:
	var day := Clock.daylight(hour)
	var twilight := Clock.twilight(hour)
	env.background_color = Color("#19243C").lerp(Color("#9BA9BA"),day).lerp(Color("#625C79"),twilight*0.35)
	env.ambient_light_color = Color("#6885C7").lerp(Color("#D5DFEC"),day)
	env.ambient_light_energy = lerpf(0.35,0.82,day)
	env.fog_light_color = env.background_color
	env.fog_density = lerpf(0.013,0.003,day)
	sun.light_energy = lerpf(0.14,1.15,day)
	sun.light_color = Color("#91ADFF").lerp(Color("#FFF0D7"),day)
	for lamp: OmniLight3D in lamps:
		lamp.light_energy = (1.0-day)*2.8
	for slot: String in materials:
		var m: ShaderMaterial = materials[slot]
		m.set_shader_parameter("emission_value",(1.0-day)*(1.2 if slot=="warm_windows" else (0.32 if slot=="cool_windows" else 0.0)))
	road.set_shader_parameter("wetness",wet)

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=3 or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="mobile":
		_fail("expected layout, style and output root; mobile graphics required")
		return
	var layout_path: String = args[0]
	var style_path: String = args[1]
	var base: String = args[2]
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(layout_path))
	var style: Variant = JSON.parse_string(FileAccess.get_file_as_string(style_path))
	if not raw is Dictionary or not style is Dictionary or raw.get("units")!="m":
		_fail("invalid definition")
		return
	var layout: Dictionary = raw
	for slot: String in style["materials"]:
		var s: Dictionary = style["materials"][slot]
		var kind: int = 0
		if slot=="masonry":
			kind=1
		elif slot=="metal" or slot=="roof":
			kind=2
		elif "windows" in slot or slot=="glass":
			kind=3
		materials[slot]=_mat(Color(s["preview_color"]),kind,float(s["roughness"]),float(s["metallic"]))
	vp=SubViewport.new()
	vp.size=Vector2i(1280,720)
	vp.own_world_3d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	vp.msaa_3d=Viewport.MSAA_2X
	root.add_child(vp)
	stage=Node3D.new()
	vp.add_child(stage)
	var packed: Dictionary = {}
	for asset: String in layout["roots"]:
		var path: String = base+"/"+asset+".glb"
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(path,state)!=OK:
			_fail("missing or invalid GLB "+asset)
			return
		var model := doc.generate_scene(state) as Node3D
		if model==null:
			_fail("empty GLB "+asset)
			return
		packed[asset]=model
		geometry[asset]=FileAccess.get_sha256(path)
	for e: Dictionary in layout["entities"]:
		var kind: String = e["kind"]
		entity_counts[kind] = int(entity_counts.get(kind,0))+1
		var source: Node3D = packed[e["asset"]]
		var model := source.duplicate() as Node3D
		model.name=StringName(e["id"])
		stage.add_child(model)
		model.position=_v(e["position"])
		model.rotation.y=float(e["quarter_turns"])*PI/2.0
		if not _bind(model):
			_fail("unbound imported material")
			return
	for model: Node3D in packed.values():
		model.free()
	var length: float = float(layout["length_m"])
	var width: float = float(layout["road_width_m"])
	var sidewalk: float = float(layout["sidewalk_width_m"])
	road=_mat(Color("#34404A"),4,0.85)
	var pavement := _mat(Color("#77736C"),5,0.88)
	var curb := _mat(Color("#A6A09A"),0,0.85)
	var iron := _mat(Color("#34445F"),2,0.62,0.4)
	var paint := _mat(Color("#A9A69A"),5,0.88)
	var lamp_glass := _mat(Color("#FFD0A0"),3,0.4)
	materials["lamp_glass"]=lamp_glass
	_box(Vector3(0,-0.27,0),Vector3(length+8,0.30,116),pavement)
	for side: float in [-1.0,1.0]:
		_box(Vector3(0,-0.02,side*(width/2+sidewalk+24.0)),Vector3(length+8,0.28,48.0),pavement)
	_box(Vector3(0,-0.15,0),Vector3(length,0.30,width),road)
	for sign_value: float in [-1.0,1.0]:
		_box(Vector3(0,0.06,sign_value*(width/2+sidewalk/2)),Vector3(length,0.12,sidewalk),pavement)
		_box(Vector3(0,0.07,sign_value*(width/2+0.08)),Vector3(length,0.14,0.16),curb)
	for i: int in range(-14,15):
		_box(Vector3(i*5,0.008,0),Vector3(2.5,0.016,0.10),paint)
	for p: Array in layout["lights"]:
		var pos := _v(p)
		_box(pos+Vector3(0,2.3,0),Vector3(0.13,4.6,0.13),iron)
		_box(pos+Vector3(0,4.55,0),Vector3(0.48,0.16,0.48),iron)
		_box(pos+Vector3(0,4.40,0),Vector3(0.38,0.13,0.38),lamp_glass)
		var lamp := OmniLight3D.new()
		lamp.position=pos+Vector3(0,4.30,0)
		lamp.light_color=Color("#FFD0A0")
		lamp.omni_range=13.0
		lamp.shadow_enabled=false
		stage.add_child(lamp)
		lamps.append(lamp)
	env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.fog_enabled=true
	var world := WorldEnvironment.new()
	world.environment=env
	stage.add_child(world)
	sun=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-42,-32,0)
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=145.0
	stage.add_child(sun)
	camera=Camera3D.new()
	camera.near=0.1
	camera.far=350.0
	stage.add_child(camera)
	camera.current=true
	var sig := _signature()
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(base+"/frames"))!=OK:
		_fail("cannot create frames")
		return
	for condition: Dictionary in layout["conditions"]:
		_conditions(float(condition["hour"]),float(condition["wetness"]))
		lamp_glass.set_shader_parameter("emission_value",(1.0-Clock.daylight(float(condition["hour"])))*2.0)
		for view: Dictionary in layout["views"]:
			camera.position=_v(view["position"])
			camera.look_at(_v(view["target"]),Vector3.UP)
			camera.fov=float(view["fov"])
			for i: int in range(12):
				await process_frame
				await RenderingServer.frame_post_draw
			if _signature()!=sig:
				_fail("geometry changed during capture")
				return
			var name: String = condition["id"]+"_"+view["id"]+".png"
			var path: String = base+"/frames/"+name
			var im := vp.get_texture().get_image()
			if im.is_empty() or im.save_png(path)!=OK:
				_fail("cannot save frame")
				return
			frames[name]=FileAccess.get_sha256(path)
	var metadata := FileAccess.open(base+"/frames/metadata.json",FileAccess.WRITE)
	if metadata==null:
		_fail("cannot write metadata")
		return
	metadata.store_string(JSON.stringify({"scope":"diagnostic_only","definition_sha256":FileAccess.get_sha256(layout_path),"style_sha256":FileAccess.get_sha256(style_path),"geometry_signature":sig,"assets":geometry,"building_count":entity_counts.get("building",0),"entity_counts":entity_counts,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"frames":frames,"views":layout["views"],"conditions":layout["conditions"]},"\t"))
	metadata.close()
	quit(0)
