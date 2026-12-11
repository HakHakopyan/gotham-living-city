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

func load_model(path: String, digest: String) -> Node3D:
	if not checked(FileAccess.get_sha256(path) == digest,"input digest " + path):
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if not checked(doc.append_from_file(path,state) == OK,"import " + path):
		return null
	var model := doc.generate_scene(state,60) as Node3D
	if not checked(model != null,"generate scene " + path):
		return null
	world.add_child(model)
	return model

func start_clip(model: Node3D) -> AnimationPlayer:
	var players := model.find_children("*","AnimationPlayer",true,false)
	if not checked(players.size() == 1,"animation player inventory"):
		return null
	var player := players[0] as AnimationPlayer
	if not checked(player.has_animation("steering"),"steering animation missing"):
		return null
	player.play("steering")
	player.pause()
	return player

func vec(row: Array) -> Vector3:
	return Vector3(row[0],row[1],row[2])

func shot(path: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	if checked(img != null and img.get_width() == 960 and img.get_height() == 640,"capture dimensions"):
		checked(img.save_png(path)==OK,"save " + path)
		rows.append({"png":path.get_file(),"sha256":FileAccess.get_sha256(path)})

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		quit(2)
		return
	var renderer := RenderingServer.get_current_rendering_method()
	if renderer != args[2]:
		printerr("requested renderer unavailable: ",renderer)
		quit(3)
		return
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]+"/motion.json"))
	make_scene()
	var bike := load_model(args[0]+"/bike.glb",spec["bike_sha256"])
	var rider := load_model(args[0]+"/rider.glb",spec["rider_sha256"])
	if bike == null or rider == null:
		quit(4)
		return
	var bp := start_clip(bike)
	var rp := start_clip(rider)
	var skels := rider.find_children("*","Skeleton3D",true,false)
	var fork := bike.find_child("Fork",true,false) as Node3D
	if not checked(skels.size() == 1 and fork != null and bp != null and rp != null,"animation scene inventory"):
		quit(5)
		return
	var skel := skels[0] as Skeleton3D
	checked(skel.get_bone_count()==65,"joint count")
	var skin_meshes := 0
	var triangles := 0
	var surfaces := 0
	for model in [bike,rider]:
		for item in model.find_children("*","MeshInstance3D",true,false):
			var mi := item as MeshInstance3D
			if mi.skin != null:
				skin_meshes += 1
			for i in mi.mesh.get_surface_count():
				surfaces += 1
				var arrays := mi.mesh.surface_get_arrays(i)
				var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				triangles += (indices.size() if not indices.is_empty() else vertices.size()) / 3
	checked(skin_meshes==3 and triangles==39409 and surfaces==26,"skinned mesh/triangle inventory")
	var max_bone := 0.0
	var max_fork := 0.0
	var samples := []
	camera.position=Vector3(3.2,1.95,3.8)
	camera.look_at(Vector3(0,0.95,0))
	for s in spec["samples"]:
		bp.seek(s["time"],true)
		rp.seek(s["time"],true)
		skel.force_update_all_bone_transforms()
		var bone_error := 0.0
		for n in s["bones"]:
			var i := skel.find_bone(n)
			if not checked(i >= 0,"missing bone " + n):
				continue
			var p := skel.global_transform * skel.get_bone_global_pose(i).origin
			bone_error=maxf(bone_error,p.distance_to(vec(s["bones"][n])))
		max_bone=maxf(max_bone,bone_error)
		var fork_error := 0.0
		for i in 3:
			var want := Vector3(s["fork_basis"][0][i],s["fork_basis"][1][i],s["fork_basis"][2][i])
			fork_error=maxf(fork_error,fork.global_transform.basis[i].distance_to(want))
		max_fork=maxf(max_fork,fork_error)
		samples.append({"frame":s["frame"],"time":s["time"],"bone_error_m":bone_error,"fork_basis_error":fork_error})
		if int(s["frame"]) % 4 == 0:
			await shot(args[1]+"/frame_%03d.png" % int(s["frame"]))
	checked(max_bone<0.0002,"bone pose parity")
	checked(max_fork<0.0002,"fork pose parity")
	var evidence := {"scope":"actual source skeleton animation, stationary steering; no grip correction, art or device acceptance", "engine":Engine.get_version_info(),"renderer":renderer,"adapter":RenderingServer.get_video_adapter_name(),"api":RenderingServer.get_video_adapter_api_version(),"rows":rows,"samples":samples,"max_bone_error_m":max_bone,"max_fork_basis_error":max_fork,"triangles":triangles,"surfaces":surfaces,"skin_meshes":skin_meshes,"bone_count":skel.get_bone_count(),"failures":failures}
	var file := FileAccess.open(args[1]+"/capture.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(evidence,"  "));file.close()
	print(JSON.stringify({"renderer":renderer,"rows":rows.size(),"max_bone_error_m":max_bone,"max_fork_basis_error":max_fork,"failures":failures}))
	quit(0 if failures.is_empty() and rows.size() == 31 else 1)
