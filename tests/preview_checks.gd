extends SceneTree
const Layout = preload("res://city/district_layout.gd")
const Route = preload("res://engine/camera/camera_route.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
var failures: int = 0

func _initialize() -> void:
	var first: Array[Dictionary] = Layout.buildings()
	var second: Array[Dictionary] = Layout.buildings()
	_check(first == second and first.size() == 9, "fixed layout")
	var ids: Dictionary = {}
	for b: Dictionary in first:
		_check(not ids.has(b["id"]), "unique building id")
		ids[b["id"]] = true
		for road: float in Layout.ROAD_CENTERS:
			_check(absf(float(b["x"]) - road) >= float(b["w"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of north-south roads")
			_check(absf(float(b["z"]) - road) >= float(b["d"]) / 2.0 + Layout.ROAD_WIDTH / 2.0, "building clear of east-west roads")
	first[0]["h"] = -1.0
	_check(Layout.buildings() == second, "layout copy cannot mutate canonical data")
	_check(Route.position_at(0.0).is_equal_approx(Route.position_at(Route.DURATION)), "camera loop")
	_check(Route.target_at(0.0).is_equal_approx(Route.target_at(Route.DURATION)), "target loop")
	for i: int in range(960):
		var p: Vector3 = Route.position_at(float(i) / 10.0)
		_check(Vector2(p.x, p.z).length() > 99.0 and p.y > 0.0, "exterior camera clearance")
	_check(Clock.daylight(12.0) > 0.99 and Clock.daylight(0.0) < 0.01, "day and night")
	_check(is_equal_approx(Clock.daylight(2.0), Clock.daylight(26.0)), "clock wraps")
	_check(Clock.twilight(6.0) > Clock.twilight(12.0), "dawn")
	print("Failures: ", failures)
	quit(0 if failures == 0 else 1)

func _check(condition: bool, label: String) -> void:
	if not condition:
		failures += 1
		push_error(label)
