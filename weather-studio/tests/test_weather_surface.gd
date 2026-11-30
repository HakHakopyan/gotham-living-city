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
	print("Weather surface tests PASS")
	quit(0)
