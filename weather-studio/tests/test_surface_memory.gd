extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func require(ok: bool, code: int) -> bool:
	if not ok:
		push_error("Surface memory assertion %d" % code)
		quit(code)
	return ok

func _run() -> void:
	var cold := SurfaceWeatherMemory.new()
	var sheltered := SurfaceWeatherMemory.new()
	var wall := SurfaceWeatherMemory.new()
	var absorbent := SurfaceWeatherMemory.new()
	for i in 100:
		cold.advance(0.1,0.1,0.0,-5,1,1,1,0,0)
		sheltered.advance(0.1,0.1,0.0,-5,0,1,1,0,0)
		wall.advance(0.1,0.1,0.0,-5,1,0,1,0,0)
		absorbent.advance(0.1,0.0,0.1,5,1,1,1,1,0)
	if not require(is_equal_approx(cold.snow_mm,1.0) and sheltered.snow_mm == 0.0 and wall.snow_mm == 0.0 and absorbent.water_mm < 1.0,1):
		return
	cold.advance(0.1,0,0,-5,1,1,1,0,0)
	if not require(is_equal_approx(cold.snow_mm,1.0),2):
		return
	for i in 100:
		cold.advance(0.1,0,0,10,1,1,1,0,0)
	if not require(cold.snow_mm < 1.0 and cold.water_mm > 0.0 and is_equal_approx(cold.snow_mm+cold.water_mm+cold.removed_mm,cold.received_mm),3):
		return
	if not require(not cold.advance(0.1,NAN,0,0,1,1,1,0,0),4):
		return
	var hosts: Array[RuntimeComponentHost] = []
	var components: Array[WeatherRuntimeComponent] = []
	var proxies: Array[WeatherSurfaceProxy] = []
	for i in 2:
		var host := RuntimeComponentHost.new()
		host.set_process(false)
		root.add_child(host)
		var registry := WeatherSurfaceRegistry.new()
		var surface := WeatherSurfaceProxy.new()
		surface.surface_id = &"sample"
		root.add_child(surface)
		if not require(registry.register_surface(surface),5):
			return
		var weather := WeatherRuntimeComponent.new()
		weather.surfaces = registry
		host.context.set_quality(float(i))
		if not require(host.register_component(weather) and host.start(),6):
			return
		hosts.append(host)
		components.append(weather)
		proxies.append(surface)
	for i in 100:
		hosts[0].tick(0.1)
		for substep in 5:
			hosts[1].tick(0.02)
	var a := components[0].surface_snapshot(&"sample")
	var b := components[1].surface_snapshot(&"sample")
	if not require(not a.is_empty() and a == b and a["snow_water_equivalent_mm"] > 0,7):
		return
	var reg := components[0].surfaces
	if not require(reg.unregister_surface(&"sample") and components[0].surface_snapshot(&"sample").is_empty(),8):
		return
	if not require(reg.register_surface(proxies[0]),9):
		return
	hosts[0].tick(0.1)
	if not require(components[0].surface_snapshot(&"sample")["snow_water_equivalent_mm"] < a["snow_water_equivalent_mm"],10):
		return
	var cover := AABB(Vector3(-2,-0.1,-2), Vector3(4,3,4))
	if not require(reg.set_shelters([cover]) and not reg.set_shelters([AABB()]),11):
		return
	var previous: Dictionary = components[0].surface_snapshot(&"sample")
	components[0].state.rain_rate_mm_s = 0.1
	hosts[0].tick(0.1)
	hosts[1].tick(0.1)
	if not require(components[0].surface_snapshot(&"sample")["received_mm"] == previous["received_mm"] and components[1].surface_snapshot(&"sample")["received_mm"] > b["received_mm"],12):
		return
	proxies[0].position.x = 5.0
	hosts[0].tick(0.1)
	if not require(components[0].surface_snapshot(&"sample")["received_mm"] > previous["received_mm"],13):
		return
	for host in hosts:
		host.stop()
	print("Weather surface memory tests PASS")
	quit(0)
