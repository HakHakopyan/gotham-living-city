extends SceneTree

var failures: Array[String] = []
var samples: Array = []
func _initialize() -> void:
	call_deferred("_run")
func check_(ok: bool, msg: String) -> void:
	if not ok:
		failures.append(msg)
func coords(p: Vector3) -> Array:
	return [p.x,p.y,p.z]
func _run() -> void:
	var input := OS.get_cmdline_user_args()
	if input.size() != 3:
		quit(2)
		return
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(input[1]))
	if FileAccess.get_sha256(input[0]) != spec["source_sha256"]:
		quit(3)
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(input[0],state) != OK:
		quit(4)
		return
	var scene := Node3D.new()
	root.add_child(scene)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("263143")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("a6bad7")
	env.environment.ambient_light_energy = 0.65
	scene.add_child(env)
	var model := doc.generate_scene(state) as Node3D
	scene.add_child(model)
	var body := model.find_child("Body",true,false) as Node3D
	if model.name == "Body": body=model
	var fork := model.find_child("Fork",true,false) as Node3D
	var front := model.find_child("Wheel_Front",true,false) as Node3D
	var rear := model.find_child("Wheel_Rear",true,false) as Node3D
	if body == null or fork == null or front == null or rear == null:
		quit(5)
		return
	var by_name := {"Body":body,"Fork":fork}
	var points := {}
	for key: String in spec["anchors"]:
		var a: Dictionary = spec["anchors"][key]
		var mark := Marker3D.new()
		mark.name = key
		by_name[a["parent"]].add_child(mark)
		mark.position=Vector3(a["local_m"][0],a["local_m"][1],a["local_m"][2])
		points[key]=mark
	var initial_fork := fork.transform
	var initial_front := front.transform
	var initial_rear := rear.transform
	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees=Vector3(-42,-40,0)
	key_light.light_color=Color("ffe2b6")
	key_light.light_energy=1.35
	key_light.shadow_enabled=true
	scene.add_child(key_light)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees=Vector3(-32,145,0)
	fill.light_color=Color("aec6ed")
	fill.light_energy=0.75
	scene.add_child(fill)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size=Vector2(12,12)
	floor.mesh=plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color=Color("303c4d")
	mat.roughness=0.92
	floor.material_override=mat
	floor.position.y=-0.002
	scene.add_child(floor)
	var cam := Camera3D.new()
	cam.fov=36
	scene.add_child(cam)
	cam.current=true
	cam.position=Vector3(3.2,1.95,3.8)
	cam.look_at(Vector3(0,0.65,0))
	var first: Dictionary={}
	for i in range(49):
		# Stationary mechanical rig: swing steering, spin wheels, do not claim road simulation.
		var angle := 15.0*sin(TAU*float(i)/48.0)
		fork.transform=initial_fork
		fork.rotate_object_local(Vector3.UP,deg_to_rad(angle))
		front.transform=initial_front
		rear.transform=initial_rear
		front.rotate_object_local(Vector3.RIGHT,TAU*float(i)/48.0)
		rear.rotate_object_local(Vector3.RIGHT,TAU*float(i)/48.0)
		var row := {"frame":i,"steer_deg":angle,"anchors":{}}
		for k in points:
			row["anchors"][k]=coords(points[k].global_position)
		if i==0: first=row["anchors"].duplicate(true)
		for k in ["seat","foot_left","foot_right"]:
			check_(row["anchors"][k]==first[k],"fixed body contact moved: "+k)
		samples.append(row)
		if i % 2 == 0:
			await process_frame
			await RenderingServer.frame_post_draw
			var im := root.get_texture().get_image()
			check_(im != null and im.get_width()==960 and im.get_height()==640,"invalid capture dimensions")
			if im != null: check_(im.save_png(input[2]+"/frame_%03d.png"%i)==OK,"capture failed")
	# Additional same actual model from the opposite side and direct profile.
	fork.transform=initial_fork
	front.transform=initial_front
	rear.transform=initial_rear
	for v in [Vector3(-3.2,1.95,-3.8),Vector3(4.1,1.3,0)]:
		cam.position=v
		cam.look_at(Vector3(0,0.65,0))
		await process_frame
		await RenderingServer.frame_post_draw
		check_(root.get_texture().get_image().save_png(input[2]+("/rear.png" if v.x<0 else "/side.png"))==OK,"view capture failed")
	var evidence := {"scope":"actual Godot isolated desktop compatibility stationary articulation; no rider, no prepared parity, no Mobile Vulkan, no art acceptance", "engine":Engine.get_version_info(), "source_sha256":spec["source_sha256"],"rendering_method":RenderingServer.get_current_rendering_method(),"failures":failures,"samples":samples}
	var file:=FileAccess.open(input[2]+"/capture.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(evidence,"  "))
	file.close()
	print(JSON.stringify({"failures":failures,"samples":samples.size()}))
	quit(0 if failures.is_empty() else 1)
