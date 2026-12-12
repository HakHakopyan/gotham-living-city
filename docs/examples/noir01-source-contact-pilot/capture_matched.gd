extends SceneTree

# Isolated static contact-pose parity, never a production/runtime art gate.
var world: Node3D
var camera: Camera3D
var rows: Array = []
var failures: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func checked(ok: bool, message: String) -> bool:
	if not ok:
		failures.append(message)
	return ok

func make_scene() -> void:
	world = Node3D.new()
	root.add_child(world)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color("263143")
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("a6bad7")
	environment.environment.ambient_light_energy = 0.65
	world.add_child(environment)
	for lighting in [[Vector3(-42,-40,0),Color("ffe2b6"),1.35], [Vector3(-32,145,0),Color("aec6ed"),0.75]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = lighting[0]
		light.light_color = lighting[1]
		light.light_energy = lighting[2]
		light.shadow_enabled = true
		world.add_child(light)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12,12)
	ground.mesh = plane
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("303c4d")
	material.roughness = 0.92
	ground.material_override = material
	ground.position.y = -0.002
	world.add_child(ground)
	camera = Camera3D.new()
	camera.fov = 36
	world.add_child(camera)
	camera.current = true

func capture(path: String, digest: String, output: String, view: String, eye: Vector3, target: Vector3) -> void:
	if not checked(FileAccess.get_sha256(path) == digest, "input digest " + path):
		return
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if not checked(document.append_from_file(path,state) == OK,"import " + path):
		return
	var model := document.generate_scene(state) as Node3D
	if not checked(model != null,"generate scene " + path):
		return
	world.add_child(model)
	var all_meshes := model.find_children("*","MeshInstance3D",true,false)
	if model is MeshInstance3D:
		all_meshes.append(model)
	var surfaces := 0
	var triangles := 0
	for item in all_meshes:
		var mesh := (item as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i in mesh.get_surface_count():
			surfaces += 1
			var arrays := mesh.surface_get_arrays(i)
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			triangles += (indices.size() if not indices.is_empty() else vertices.size()) / 3
	checked(surfaces == 26 and triangles == 39409,"import inventory " + path)
	camera.position = eye
	camera.look_at(target)
	for i in range(3):
		await process_frame
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if checked(image != null and image.get_width() == 960 and image.get_height() == 640,"capture dimensions"):
		checked(image.save_png(output) == OK,"save " + output)
		rows.append({"png":output.get_file(),"sha256":FileAccess.get_sha256(output),"input_sha256":digest,"view":view,"surfaces":surfaces,"triangles":triangles})
	world.remove_child(model)
	model.queue_free()
	await process_frame

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		quit(2)
		return
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var renderer := RenderingServer.get_current_rendering_method()
	if renderer != args[2]:
		printerr("requested renderer unavailable: ",renderer)
		quit(3)
		return
	make_scene()
	for name in ["left","centre","right"]:
		var views := [["three_quarter",Vector3(3.2,1.95,3.8),Vector3(0,0.95,0)], ["profile",Vector3(4.5,1.4,0),Vector3(0,0.95,0)]]
		for view in views:
			for variant in ["source","prepared"]:
				var entry: Dictionary = spec[name][variant]
				var out: String = args[1] + "/" + name + "_" + view[0] + "_" + variant + ".png"
				await capture(entry["path"],entry["sha256"],out,view[0],view[1],view[2])
	var evidence := {"scope":"matched static pose import and capture; no grip correction, art or device acceptance", "engine":Engine.get_version_info(),"renderer":renderer,"adapter":RenderingServer.get_video_adapter_name(),"api":RenderingServer.get_video_adapter_api_version(),"rows":rows,"failures":failures}
	var file := FileAccess.open(args[1]+"/capture.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(evidence,"  "));file.close()
	print(JSON.stringify({"renderer":renderer,"rows":rows.size(),"failures":failures}))
	quit(0 if failures.is_empty() and rows.size() == 12 else 1)
