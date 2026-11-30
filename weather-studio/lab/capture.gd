extends SceneTree
# Fixed-step real renderer capture. Run with a display, never --headless.
func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path():
		push_error("Expected absolute output directory")
		quit(1)
		return
	var output: String = args[0]
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		quit(2)
		return
	root.size = Vector2i(720, 960)
	var packed := load("res://lab/lab.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)
	var host: RuntimeComponentHost
	for child in scene.get_children():
		if child is RuntimeComponentHost:
			host = child as RuntimeComponentHost
	if host == null:
		quit(3)
		return
	host.set_process(false)
	var weather: WeatherRuntimeComponent
	for child in host.get_children():
		if child is WeatherRuntimeComponent:
			weather = child as WeatherRuntimeComponent
	if weather == null or weather.snapshot().size() != WeatherSnow.COUNT:
		quit(4)
		return
	for frame in range(90):
		host.tick(1.0 / 30.0)
		await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img == null or img.is_empty() or img.get_size() != Vector2i(720, 960):
			quit(5)
			return
		var filename := output.path_join("frame_%04d.png" % frame)
		if img.save_png(filename) != OK:
			quit(6)
			return
	var metadata := {"schema": 1, "frames": 90, "fps": 30, "width": 720, "height": 960, "seed": weather.state.seed, "renderer": RenderingServer.get_current_rendering_method(), "engine": Engine.get_version_info()["string"], "simulation_seconds": host.context.simulation_seconds}
	var file := FileAccess.open(output.path_join("metadata.json"), FileAccess.WRITE)
	if file == null:
		quit(7)
		return
	file.store_string(JSON.stringify(metadata, "\t"))
	file.close()
	host.stop()
	quit(0)
