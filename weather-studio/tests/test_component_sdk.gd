extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var host := RuntimeComponentHost.new()
	host.set_process(false)
	root.add_child(host)
	var weather := WeatherRuntimeComponent.new()
	if not host.register_component(weather):
		quit(1)
		return
	var duplicate := WeatherRuntimeComponent.new()
	var rejected := not host.register_component(duplicate)
	duplicate.free()
	if not rejected or not host.start() or host.start():
		quit(2)
		return
	var initial := weather.snapshot()
	host.context.visible = false
	host.tick(0.1)
	if initial != weather.snapshot() or host.context.simulation_seconds != 0.0:
		quit(3)
		return
	host.context.visible = true
	host.tick(0.1)
	if initial == weather.snapshot() or host.context.set_quality(-1.0):
		quit(4)
		return
	host.stop()
	if not weather.snapshot().is_empty():
		quit(5)
		return
	if not host.start() or initial != weather.snapshot():
		quit(6)
		return
	host.stop()
	print("SDK contract tests PASS")
	quit(0)
