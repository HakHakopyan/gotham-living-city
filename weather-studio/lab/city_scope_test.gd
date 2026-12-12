extends SceneTree
const Look = preload("res://lab/city_rain_look.gd")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var looks := {"version":1,"projects":{"district-a":{
		"visual_intensity":0.65,"lamp_color":[0.9,0.8,0.7],
		"puddle_warm":[0.8,0.6,0.4],"puddle_cool":[0.2,0.3,0.4]
	}}}
	var profile: Dictionary = Look.resolve("district-a", looks)
	if profile.is_empty() or not Look.resolve("district-b", looks).is_empty() or not Look.resolve("district-a-extra", looks).is_empty():
		fail("exact project profile selection")
		return
	var malformed := profile.duplicate(true)
	malformed["lamp_color"] = [1.0, 0.0]
	if not Look.validate(malformed).is_empty():
		fail("malformed profile fallback")
		return
	profile["visual_intensity"] = 0.1
	if is_equal_approx(float(Look.resolve("district-a", looks)["visual_intensity"]), 0.1):
		fail("profile copy isolation")
		return
	var hosts: Array[RuntimeComponentHost] = []
	var components: Array[WeatherRuntimeComponent] = []
	for world in 2:
		var host := RuntimeComponentHost.new()
		host.set_process(false)
		root.add_child(host)
		var registry := WeatherSurfaceRegistry.new()
		if not registry.set_shelters([AABB(Vector3(9,-0.1,-1),Vector3(2,3,2))]):
			fail("shelter")
			return
		for zone in ["road", "far", "shelter"]:
			var p := WeatherSurfaceProxy.new()
			p.surface_id = StringName(zone)
			var positions := {"road": 0.0, "far": 10000.0, "shelter": 10.0}
			p.position = Vector3(positions[zone], 0, 0)
			p.drainage_per_second = 0.02
			root.add_child(p)
			if not registry.register_surface(p):
				fail("register")
				return
		var weather := WeatherRuntimeComponent.new()
		weather.surfaces = registry
		weather.state.snow_rate_mm_s = 0.0
		weather.state.rain_rate_mm_s = 0.1
		weather.state.air_temperature_c = 12.0
		host.context.set_quality(float(world))
		if not host.register_component(weather) or not host.start():
			fail("start")
			return
		hosts.append(host)
		components.append(weather)
	for i in 100:
		for host in hosts:
			host.tick(0.1)
	var near := components[0].surface_snapshot(&"road")
	if near != components[0].surface_snapshot(&"far") or near != components[1].surface_snapshot(&"road") or near["surface_water_mm"] <= 0 or components[0].surface_snapshot(&"shelter")["surface_water_mm"] != 0:
		fail("exposure, distance or quality")
		return
	components[0].state.rain_rate_mm_s = 0.2
	for i in 10:
		for host in hosts:
			host.tick(0.1)
	if not components[0].surface_snapshot(&"road")["surface_water_mm"] > components[1].surface_snapshot(&"road")["surface_water_mm"]:
		fail("world isolation")
		return
	components[0].state.rain_rate_mm_s = 0.0
	var wet: float = components[0].surface_snapshot(&"road")["surface_water_mm"]
	for i in 100:
		hosts[0].tick(0.1)
	if not components[0].surface_snapshot(&"road")["surface_water_mm"] < wet:
		fail("drainage")
		return
	var cold := SurfaceWeatherMemory.new()
	var warm := SurfaceWeatherMemory.new()
	cold.snow_mm = 1.0
	warm.snow_mm = 1.0
	for i in 100:
		cold.advance(0.1, 0, 0, -5, 1, 1, 1, 0, 0)
		warm.advance(0.1, 0, 0, 12, 1, 1, 1, 0, 0)
	if not cold.snow_mm == 1.0 or not warm.snow_mm < cold.snow_mm or not is_equal_approx(warm.snow_mm + warm.water_mm, 1.0):
		fail("temperature melt or mass balance")
		return
	for host in hosts:
		host.stop()
	print("City scope diagnostic PASS: independent hosts, quality, exposure, drainage, temperature melt")
	quit(0)

func fail(label: String) -> void:
	push_error("City scope diagnostic failed: " + label)
	quit(1)
