extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var registry := WeatherSurfaceRegistry.new()
	var surface := WeatherSurfaceProxy.new()
	surface.surface_id = &"lab.roof"
	root.add_child(surface)
	if not registry.register_surface(surface) or registry.register_surface(surface):
		quit(1)
		return
	if not is_equal_approx(registry.first_hit(Vector3(0,2,0), Vector3(0,-2,0)), 0.375):
		quit(2)
		return
	if registry.first_hit(Vector3(2,2,0), Vector3(2,-2,0)) != -1.0:
		quit(3)
		return
	surface.position.x = 2.0
	if registry.first_hit(Vector3(0,2,0), Vector3(0,-2,0)) != -1.0 or not is_equal_approx(registry.first_hit(Vector3(2,2,0), Vector3(2,-2,0)),0.375):
		quit(4)
		return
	if not registry.unregister_surface(&"lab.roof") or registry.first_hit(Vector3(2,2,0),Vector3(2,-2,0)) != -1.0:
		quit(5)
		return
	surface.bounds = AABB(Vector3.ZERO,Vector3.ZERO)
	if registry.register_surface(surface):
		quit(6)
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 12345
	for i in 32:
		var patch := WeatherSurfaceProxy.new()
		patch.surface_id = StringName("test.%d" % i)
		root.add_child(patch)
		patch.position = Vector3(rng.randf_range(-10,10),rng.randf_range(-3,3),rng.randf_range(-10,10))
		patch.rotation = Vector3(.3,.4,.2)*float(i)
		patch.scale = Vector3(1.0,0.5,2.0)
		if not registry.register_surface(patch):
			quit(7)
			return
	for pass_id in 2:
		var batch := registry.contact_batch()
		for i in 2000:
			var a := Vector3(rng.randf_range(-12,12),rng.randf_range(-5,5),rng.randf_range(-12,12))
			var b := a + Vector3(rng.randf_range(-4,4),rng.randf_range(-4,4),rng.randf_range(-4,4))
			if not is_equal_approx(registry.first_hit(a,b),registry.first_hit_batch(a,b,batch)):
				push_error("Broadphase mismatch")
				quit(8)
				return
		for patch in registry.live_surfaces():
			patch.position.x += 3.0
	print("Weather surface tests PASS")
	quit(0)
