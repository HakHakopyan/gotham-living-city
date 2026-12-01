extends SceneTree
# Diagnostic only. Raw GRAC mesh -> exact material-slot batches, no second geometry generator.
const SHADER = preload("res://shaders/stylized_noir.gdshader")
const STYLE = "res://world-definition/stylized-noir.style.json"
const INPUT = "res://build/sn01b/inputs/mesh.json"
const OUTPUT = "res://build/sn01b/frames"
const MESH_SHA = "a70dc77b783cf74f1a6215008df0c83b6679830c9a0448f4f5eae51e91f52e95"
const WIDTH: int = 1024
const HEIGHT: int = 640
var stage: Node3D
var viewport: SubViewport
var env: Environment
var sky: ProceduralSkyMaterial
var key: DirectionalLight3D
var entry: SpotLight3D
var street: SpotLight3D
var camera: Camera3D
var materials: Dictionary = {}
var surfaces: Array[MeshInstance3D] = []
var slot_for: Dictionary = {}
var frames: Dictionary = {}
var counts: Dictionary = {}
var mesh_vertices: int = 0
var mesh_faces: int = 0

func _initialize() -> void:
	call_deferred("_capture")

func _fail(message: String) -> void:
	push_error("SN01B: "+message)
	quit(1)

func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]),float(v[2]),-float(v[1]))/100.0

func _add(mesh: Mesh, slot: String, p: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	stage.add_child(node)
	node.position = p
	surfaces.append(node)
	slot_for[node] = slot
	return node

func _box(p: Vector3, size: Vector3, slot: String) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _add(mesh,slot,p)

func _cylinder(p: Vector3, radius: float, height: float, slot: String) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 24
	return _add(mesh,slot,p)

func _build_mesh(raw: Dictionary) -> bool:
	if raw.get("schema") != 2 or not raw.get("vertices_cm") is Array or not raw.get("faces") is Array:
		return false
	var verts := PackedVector3Array()
	for v: Array in raw["vertices_cm"]:
		if v.size() != 3:
			return false
		verts.append(_vec(v))
	mesh_vertices = verts.size()
	mesh_faces = raw["faces"].size()
	if mesh_vertices != 19336 or mesh_faces != 14502:
		return false
	var batches: Dictionary = {}
	for face: Dictionary in raw["faces"]:
		var slot: String = face["slot"]
		var ids: Array = face["indices"]
		# Current candidate consists only of convex planar box faces.
		if ids.size() != 4 or not materials.has(slot):
			return false
		if not batches.has(slot):
			var tool := SurfaceTool.new()
			tool.begin(Mesh.PRIMITIVE_TRIANGLES)
			batches[slot] = tool
			counts[slot] = 0
		var st: SurfaceTool = batches[slot]
		for i: Variant in ids:
			if int(i) < 0 or int(i) >= verts.size():
				return false
		var a: Vector3 = verts[int(ids[0])]
		for j: int in range(1,ids.size()-1):
			var b: Vector3 = verts[int(ids[j])]
			var c: Vector3 = verts[int(ids[j+1])]
			var normal: Vector3 = (b-a).cross(c-a).normalized()
			if normal.length_squared()<0.99:
				return false
			# GRAC CCW outward normal -> Godot clockwise front triangle.
			for v: Vector3 in [a,c,b]:
				st.set_normal(normal)
				st.add_vertex(v)
			counts[slot] = int(counts[slot])+1
	for slot: String in batches:
		var st: SurfaceTool = batches[slot]
		var mesh := st.commit()
		if mesh == null:
			return false
		_add(mesh,slot)
	return true

func _material_definitions() -> bool:
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(STYLE))
	if not raw is Dictionary or raw.get("schema") != 1:
		return false
	materials = raw["materials"]
	materials["road"] = {"preview_color":"#34445F","roughness":0.83,"metallic":0.0,"emission_strength":0.0}
	materials["pavement"] = {"preview_color":"#8F8B92","roughness":0.92,"metallic":0.0,"emission_strength":0.0}
	materials["ground"] = {"preview_color":"#465269","roughness":0.93,"metallic":0.0,"emission_strength":0.0}
	materials["lamp_lens"] = {"preview_color":"#F4D6A0","roughness":0.25,"metallic":0.0,"emission_strength":1.8}
	return true

func _kind(slot: String) -> int:
	if slot == "masonry":
		return 1
	if slot == "metal":
		return 2
	if slot.contains("windows") or slot in ["glass","lamp_lens"]:
		return 3
	if slot == "road":
		return 4
	if slot in ["ground","pavement","roof"]:
		return 5
	return 0

func _assign(mode: String, dusk: bool) -> void:
	var cache: Dictionary = {}
	for node: MeshInstance3D in surfaces:
		var slot: String = slot_for[node]
		if not cache.has(slot):
			var d: Dictionary = materials[slot]
			var color := Color(String(d["preview_color"]))
			var emission: float = float(d["emission_strength"])*(1.0 if dusk else 0.12)
			var rough: float = float(d["roughness"])
			if slot == "road" and dusk and mode == "pbr":
				rough = 0.46
			if mode == "pbr":
				var mat := StandardMaterial3D.new()
				mat.albedo_color = color
				mat.roughness = rough
				mat.metallic = float(d["metallic"])
				mat.emission_enabled = emission > 0.0
				mat.emission = color
				mat.emission_energy_multiplier = emission
				cache[slot] = mat
			else:
				var mat := ShaderMaterial.new()
				mat.shader = SHADER
				mat.set_shader_parameter("base_tint",color)
				mat.set_shader_parameter("surface_kind",_kind(slot))
				mat.set_shader_parameter("roughness_value",rough)
				mat.set_shader_parameter("metal_value",float(d["metallic"]))
				mat.set_shader_parameter("emission_value",emission)
				mat.set_shader_parameter("wetness",0.85 if dusk else 0.0)
				mat.set_shader_parameter("stylize_light",1.0 if mode=="noir" else 0.0)
				mat.set_shader_parameter("shadow_tint",Color("#8094C2"))
				mat.set_shader_parameter("edge_tint",Color("#F4D6A0"))
				mat.set_shader_parameter("glass_sky",Color("#516B98"))
				cache[slot] = mat
		node.material_override = cache[slot]

func _spot(p: Vector3, target: Vector3, spread: float) -> SpotLight3D:
	var node := SpotLight3D.new()
	stage.add_child(node)
	node.position = p
	node.look_at(target,Vector3.UP)
	node.light_color = Color("#F4C184")
	node.spot_range = 14.0
	node.spot_angle = spread
	node.shadow_enabled = true
	return node

func _profile(dusk: bool) -> void:
	sky.sky_top_color = Color("#33486D") if dusk else Color("#7292B1")
	sky.sky_horizon_color = Color("#A18CA6") if dusk else Color("#C0CBD4")
	sky.ground_horizon_color = Color("#4A496A") if dusk else Color("#88919E")
	sky.ground_bottom_color = Color("#222B43") if dusk else Color("#637080")
	env.ambient_light_color = Color("#90A7D1") if dusk else Color("#CED7E5")
	env.ambient_light_energy = 0.62 if dusk else 0.74
	env.fog_light_color = Color("#756C91") if dusk else Color("#AABCCC")
	env.fog_density = 0.006 if dusk else 0.002
	key.light_color = Color("#9CBAF0") if dusk else Color("#FFF1DB")
	key.light_energy = 0.68 if dusk else 1.05
	entry.light_energy = 3.3 if dusk else 0.12
	street.light_energy = 2.2 if dusk else 0.0

func _frame(name: String, view: String) -> bool:
	if view == "entry":
		camera.position = Vector3(7.5,2.8,24.5)
		camera.look_at(Vector3(-0.5,3.8,11.8),Vector3.UP)
		camera.fov = 54.0
	else:
		camera.position = Vector3(24,16,43)
		camera.look_at(Vector3(0,13,0),Vector3.UP)
		camera.fov = 48.0
	for i: int in range(20):
		await process_frame
		await RenderingServer.frame_post_draw
	var im := viewport.get_texture().get_image()
	var path := OUTPUT+"/"+name+".png"
	if im.is_empty() or im.save_png(path)!=OK:
		return false
	frames[name+".png"] = FileAccess.get_sha256(path)
	return true

func _capture() -> void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="mobile":
		_fail("real Mobile renderer required")
		return
	if FileAccess.get_sha256(INPUT)!=MESH_SHA:
		_fail("GRAC mesh digest mismatch")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(INPUT))
	if not parsed is Dictionary or not _material_definitions():
		_fail("invalid source input")
		return
	viewport = SubViewport.new()
	viewport.size = Vector2i(WIDTH,HEIGHT)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_2X
	root.add_child(viewport)
	stage = Node3D.new()
	viewport.add_child(stage)
	if not _build_mesh(parsed):
		_fail("invalid GRAC geometry")
		return
	# Bounded context only: no proxy car/person/tree accepted as actual assets.
	_box(Vector3(0,-0.46,0),Vector3(128,0.8,128),"ground")
	_box(Vector3(0,-0.10,22),Vector3(100,0.18,12),"road")
	_box(Vector3(0,0.01,14.18),Vector3(100,0.24,3.35),"pavement")
	_box(Vector3(0,0.02,15.88),Vector3(100,0.23,0.20),"stone")
	_cylinder(Vector3(8.5,2.45,15.3),0.075,4.7,"metal")
	_cylinder(Vector3(8.5,0.28,15.3),0.18,0.32,"metal")
	_box(Vector3(8.5,4.75,15.60),Vector3(0.10,0.11,0.75),"metal")
	_box(Vector3(8.5,4.65,15.90),Vector3(0.36,0.14,0.45),"lamp_lens")
	_box(Vector3(8.5,4.78,15.90),Vector3(0.44,0.12,0.53),"metal")
	sky = ProceduralSkyMaterial.new()
	sky.sun_angle_max = 0.0
	var sky_resource := Sky.new()
	sky_resource.sky_material = sky
	sky_resource.radiance_size = Sky.RADIANCE_SIZE_128
	env = Environment.new()
	env.sky = sky_resource
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_sky_contribution = 0.15
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.15
	env.fog_enabled = true
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	key = DirectionalLight3D.new()
	stage.add_child(key)
	key.rotation_degrees = Vector3(-38,-31,0)
	key.shadow_enabled = true
	key.directional_shadow_max_distance = 90.0
	entry = _spot(Vector3(0,4.12,12.85),Vector3(0,0.7,14.25),66.0)
	street = _spot(Vector3(8.5,4.52,15.90),Vector3(8.5,0.0,18.3),64.0)
	camera = Camera3D.new()
	stage.add_child(camera)
	camera.near = 0.1
	camera.far = 150.0
	camera.current = true
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT))!=OK:
		_fail("output path unavailable")
		return
	for profile: String in ["neutral","dusk"]:
		var dusk: bool = profile=="dusk"
		_profile(dusk)
		for mode: String in ["pbr","surface","noir"]:
			_assign(mode,dusk)
			for view: String in ["overview","entry"]:
				if not await _frame(profile+"_"+mode+"_"+view,view):
					_fail("failed frame capture")
					return
	var f := FileAccess.open(OUTPUT+"/metadata.json",FileAccess.WRITE)
	if f == null:
		_fail("missing metadata")
		return
	f.store_string(JSON.stringify({"schema":1,"scope":"sn01b_diagnostic","mesh_sha256":MESH_SHA,
		"vertices":mesh_vertices,"faces":mesh_faces,"triangles_by_slot":counts,
		"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),
		"gpu":RenderingServer.get_video_adapter_name(),"engine":Engine.get_version_info(),
		"resolution":[WIDTH,HEIGHT],"frames":frames,
		"note":"PBR is flat palette reference; surface adds world-space variation; noir also changes direct light. No physical glass, full street, reflection probes, runtime adoption or device performance."},"\t"))
	f.close()
	quit(0)
