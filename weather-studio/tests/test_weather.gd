extends SceneTree
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var state := WeatherState.new()
	if not state.is_valid():
		quit(1)
		return
	state.intensity = -0.1
	if state.is_valid():
		quit(2)
		return
	var a := WeatherSnow.new()
	var b := WeatherSnow.new()
	a.active = false
	b.active = false
	root.add_child(a)
	root.add_child(b)
	for i in 120:
		a.advance(1.0/60)
		b.advance(1.0/60)
	if a.snapshot() != b.snapshot() or a.snapshot().size() != WeatherSnow.COUNT:
		quit(3)
		return
	for p in a.snapshot():
		if not p.is_finite() or p.x < -6 or p.x >= 6 or p.y < 0 or p.y >= 8 or p.z < -10 or p.z >= 4:
			quit(4)
			return
	print("Weather reference tests PASS")
	quit(0)
