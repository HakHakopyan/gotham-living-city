extends SceneTree
## Compare a staged World Lab scene before and after a profile is applied in a separate world.
## Run from the isolated Weather Studio staging project with the World Lab dependencies copied in.

const LOOK = preload("res://lab/city_rain_look.gd")
const WIND := Vector3(0.35, 0.0, 0.12)

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 5 or DisplayServer.get_name() == "headless":
		_fail("Expected OUTPUT PROFILE PROFILE_PROJECT CONTROL_SCENE CONTROL_PROJECT and a display renderer")
		return
	var output := args[0]
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		_fail("Cannot create the output directory")
		return

	var viewport := SubViewport.new()
	viewport.size = Vector2i(1280, 720)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var scene := load(args[3]) as PackedScene
	if scene == null:
		_fail("World Lab scene is missing from the staging project")
		return
	var control = scene.instantiate()
	control.interactive = false
	viewport.add_child(control)
	if not control.ready_ok:
		_fail("World Lab setup failed")
		return
	control.set_conditions(21.0, 0.6)
	control.set_time(2.0)
	var control_rain := _rain(control, control.lamp.global_position)
	if not control_rain.set_volume_anchor(Vector3(-33.0, 0.0, -18.0)):
		_fail("Could not anchor the control rain")
		return
	control_rain.advance(0.1, 0.8, WIND, 1.0)
	var baseline := await _frame(viewport)
	if baseline.is_empty() or baseline.save_png(output.path_join("control-before.png")) != OK:
		_fail("Cannot capture control baseline")
		return

	var isolated_world := SubViewport.new()
	isolated_world.own_world_3d = true
	root.add_child(isolated_world)
	var profiled_rain := _rain(isolated_world, Vector3(1.0, 4.0, -4.0))
	var supplied_profile: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var profile: Dictionary = LOOK.resolve(args[2], supplied_profile)
	if profile.is_empty():
		_fail("Expected the supplied profile to resolve")
		return
	LOOK.apply(profiled_rain, profile)
	var control_profile: Dictionary = LOOK.resolve(args[4], supplied_profile)
	if not control_profile.is_empty():
		_fail("The control unexpectedly resolved the supplied profile")
		return
	LOOK.apply(control_rain, control_profile)
	profiled_rain.advance(0.1, 0.8, WIND, 1.0)

	var repeat := await _frame(viewport)
	if repeat.is_empty() or repeat.save_png(output.path_join("control-after.png")) != OK:
		_fail("Cannot capture control scene")
		return
	var identical := repeat.get_data() == baseline.get_data()
	var result := {
		"scope": "existing World Lab diagnostic scene",
		"renderer": RenderingServer.get_current_rendering_method(),
		"profile_project": args[2],
		"control_project": args[4],
		"control_default_look": control_profile.is_empty(),
		"control_rgba_identical": identical,
		"control_before_sha256": FileAccess.get_sha256(output.path_join("control-before.png")),
		"control_after_sha256": FileAccess.get_sha256(output.path_join("control-after.png")),
	}
	var report := FileAccess.open(output.path_join("profile-isolation.json"), FileAccess.WRITE)
	if report == null:
		_fail("Cannot write Gotham control report")
		return
	report.store_string(JSON.stringify(result, "\t") + "\n")
	report.close()
	if not identical:
		_fail("Control pixels changed after profile activation")
		return
	print("World Lab control: default look and pixels unchanged")
	quit(0)

func _rain(world: Node, lamp: Vector3) -> CinematicSnow:
	var effect := CinematicSnow.new()
	world.add_child(effect)
	effect.configure(1701, lamp)
	effect.set_rain_mode(true)
	for child in effect.get_children():
		if child is VisualInstance3D:
			child.layers = 2
	return effect

func _frame(viewport: SubViewport) -> Image:
	for index in 24:
		await process_frame
		await RenderingServer.frame_post_draw
	return viewport.get_texture().get_image()

func _fail(message: String) -> void:
	push_error(message)
	quit(1)
