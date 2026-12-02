extends SceneTree
const Model = preload("../addons/weather_studio/core/city_weather.gd")

func _initialize() -> void:
	var a = Model.new()
	var b = Model.new()
	var rain := {"precipitation": "rain", "weather_intensity": 0.7, "wetness": 0.8, "rain_rate_mm_s": 0.02}
	if not check(a.configure(rain, true) and b.configure(rain, true), "rain setup"):
		return
	for i in 100:
		a.advance(0.1)
		for j in 5:
			b.advance(0.02)
	if not check(a.snapshot() == b.snapshot(), "fixed step subdivision"):
		return
	var water: float = a.memory.water_mm
	if not check(a.configure({"wetness": 0.0}) and a.phase == "clear" and a.memory.water_mm == water, "rain stops but water persists"):
		return
	for i in 100:
		a.advance(0.1)
	if not check(a.memory.water_mm < water and a.memory.water_mm > 0.0, "gradual drying"):
		return
	if not check(a.configure({"precipitation": "snow", "weather_intensity": 0.75, "wetness": 0.1}, true) and is_equal_approx(a.snow_cover(), 0.64), "diagnostic snow reset"):
		return
	var snow: float = a.memory.snow_mm
	if not check(a.configure({"temperature_c": -5.0}) and a.memory.snow_mm == snow, "snow persists after snowfall"):
		return
	for i in 100:
		a.advance(0.1)
	if not check(is_equal_approx(a.memory.snow_mm, snow), "cold snow stable"):
		return
	if not check(a.configure({"temperature_c": 12.0}), "warm transition"):
		return
	for i in 100:
		a.advance(0.1)
	if not check(a.memory.snow_mm < snow and is_equal_approx(a.memory.snow_mm + a.memory.water_mm + a.memory.removed_mm, a.memory.received_mm), "melt and mass balance"):
		return
	var previous: Dictionary = a.snapshot()
	if not check(not a.configure({"weather_intensity": NAN}) and not a.configure({"wind_mps": [1,2]}) and not a.advance(-1.0) and a.snapshot() == previous, "invalid inputs fail without mutation"):
		return
	print("City weather contract PASS")
	quit(0)

func check(ok: bool, label: String) -> bool:
	if not ok:
		push_error(label)
		quit(1)
	return ok
