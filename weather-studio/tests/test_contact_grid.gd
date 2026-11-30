extends SceneTree
func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var registry := WeatherSurfaceRegistry.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 9876
	var queries: Array[Vector3] = []
	for i in 1000:
		queries.append(Vector3(rng.randf_range(-4,120),rng.randf_range(-2,3),rng.randf_range(-4,120)))
	for count in [32,128,512,1024]:
		var batch: Array[Dictionary] = []
		var nodes: Array[WeatherSurfaceProxy] = []
		for i in count:
			var p := WeatherSurfaceProxy.new()
			p.surface_id = StringName("bench.%d" % i)
			root.add_child(p)
			p.position = Vector3(float(i%32)*4.0,0,float(i/32)*4.0)
			p.rotation.y = float(i%7)*0.2
			nodes.append(p)
			var box: AABB = p.global_transform * p.bounds
			batch.append({"surface":p,"bounds":box.grow(.0001)})
		var grid := WeatherContactGrid.new()
		var start := Time.get_ticks_usec()
		if not grid.build(batch):
			quit(1)
			return
		var build_us := Time.get_ticks_usec()-start
		var reference: PackedFloat32Array = []
		start = Time.get_ticks_usec()
		for a in queries:
			reference.append(registry.first_hit_batch(a,a+Vector3(0,-3,0),batch))
		var linear_us := Time.get_ticks_usec()-start
		var total := 0
		start = Time.get_ticks_usec()
		for i in queries.size():
			var a := queries[i]
			var b := a+Vector3(0,-3,0)
			var candidates := grid.candidates(a,b)
			total += candidates.size()
			if not is_equal_approx(reference[i],registry.first_hit_batch(a,b,candidates)):
				push_error("Grid equivalence failure")
				quit(2)
				return
		print("CONTACT_GRID count=%d build_us=%d linear_us=%d grid_us=%d candidates=%d full=%d" % [count,build_us,linear_us,Time.get_ticks_usec()-start,total,count*queries.size()])
		for p in nodes:
			p.free()
	print("Weather contact grid tests PASS")
	quit(0)
