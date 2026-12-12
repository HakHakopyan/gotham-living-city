extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path():
		quit(1)
		return
	var output: String = args[0]
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		quit(2)
		return
	root.size = Vector2i(720,960)
	var packed := load("res://lab/lab.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)
	var host: RuntimeComponentHost
	var ground: WeatherSurfaceProxy
	var sample: WeatherSurfaceProxy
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
	if weather == null or weather.surfaces == null:
		quit(4)
		return
	for surface in weather.surfaces.live_surfaces():
		if surface.surface_id == &"lab.ground":
			ground = surface
		elif surface.surface_id == &"lab.sample":
			sample = surface
	if ground == null or sample == null:
		quit(5)
		return
	var ground_mesh: MeshInstance3D
	for child in scene.get_children():
		if child is MeshInstance3D and child.mesh is PlaneMesh:
			ground_mesh = child as MeshInstance3D
	if ground_mesh == null or not sample.get_parent() is MeshInstance3D:
		quit(6)
		return
	# Lab-only slow drainage makes residual melt visible; not a calibrated material preset.
	ground.drainage_per_second = 0.00004
	sample.drainage_per_second = 0.0002
	var ground_visual := CinematicSurfaceVisual.new(ground_mesh,Color(0.07,0.09,0.12))
	var sample_visual := CinematicSurfaceVisual.new(sample.get_parent() as MeshInstance3D,Color(0.15,0.18,0.22))
	# Keep reference state and contact tests unchanged; candidate does not step CPU particles.
	for child in weather.get_children():
		if child is WeatherSnow:
			(child as WeatherSnow).hide()
	var cinematic := CinematicSnow.new()
	scene.add_child(cinematic)
	cinematic.configure(weather.state.seed,Vector3(1.7,4.0,-2.0))
	var layer := CanvasLayer.new()
	scene.add_child(layer)
	var label := Label.new()
	label.position = Vector2(24,24)
	label.add_theme_font_size_override("font_size",22)
	layer.add_child(label)
	var checkpoints: Array[Dictionary] = []
	for frame in WeatherCycleTimeline.FRAMES:
		WeatherCycleTimeline.apply(weather.state,frame)
		if not weather.advance_surface_time(WeatherCycleTimeline.PHYSICAL_SECONDS_PER_FRAME):
			quit(7)
			return
		cinematic.advance(1.0/WeatherCycleTimeline.FPS,weather.state.intensity,weather.state.wind)
		var g := weather.surface_snapshot(&"lab.ground")
		var s := weather.surface_snapshot(&"lab.sample")
		if g.is_empty() or s.is_empty():
			quit(8)
			return
		ground_visual.apply(g)
		sample_visual.apply(s)
		label.text = "%s  |  %.0f C\nSnow SWE %.2f mm  |  Water %.2f mm\nAccelerated lab: %02d:%02d" % [WeatherCycleTimeline.LABELS[WeatherCycleTimeline.phase(frame)],weather.state.air_temperature_c,g["snow_water_equivalent_mm"],g["surface_water_mm"],int(float(frame)*96.0/3600.0),int(float(frame)*96.0/60.0)%60]
		if frame % 225 == 224:
			checkpoints.append({"frame":frame,"phase":WeatherCycleTimeline.phase(frame),"ground":g,"sample":s})
		await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img == null or img.is_empty() or img.get_size() != Vector2i(720,960) or img.save_png(output.path_join("frame_%04d.png" % frame)) != OK:
			quit(9)
			return
	var file := FileAccess.open(output.path_join("cycle.json"),FileAccess.WRITE)
	if file == null:
		quit(10)
		return
	file.store_string(JSON.stringify({"schema":1,"fps":15,"frames":900,"physical_seconds":86400,"checkpoints":checkpoints},"\t"))
	file.close()
	host.stop()
	quit(0)
