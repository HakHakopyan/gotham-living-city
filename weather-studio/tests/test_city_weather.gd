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
	if not check(forcing_boundaries(), "physical forcing boundary"):
		return
	if not check(atmosphere_contract(), "atmosphere contract"):
		return
	print("City weather contract PASS")
	quit(0)

func check(ok: bool, label: String) -> bool:
	if not ok:
		push_error(label)
		quit(1)
	return ok

# A transition is a boundary in physical time, even between fixed steps.
func forcing_boundaries() -> bool:
	var rain := {"precipitation": "rain", "weather_intensity": 0.7, "rain_rate_mm_s": 0.02, "temperature_c": 6.0, "wetness": 0.3}
	var dry := {"temperature_c": 6.0, "wetness": 0.3}
	var snow := {"precipitation": "snow", "weather_intensity": 0.75, "snow_rate_mm_s": 0.03, "temperature_c": -5.0, "snow_cover": 0.4}
	var warm := {"temperature_c": 12.0, "snow_cover": 0.4}
	var heavy := {"precipitation": "rain", "weather_intensity": 1.0, "rain_rate_mm_s": 0.08, "temperature_c": 6.0, "wetness": 0.3}
	var pairs := [[rain, dry], [dry, rain], [snow, warm], [warm, snow], [rain, heavy], [heavy, dry]]
	var failed := 0
	for pair: Array in pairs:
		var actual = Model.new()
		var oracle = Model.new()
		if not actual.configure(pair[0], true) or not oracle.configure(pair[0], true):
			return false
		# Directly integrate the old forcing for its exact elapsed time.
		if not actual.advance(0.04) or not actual.advance(0.03):
			return false
		if not oracle.memory.advance(0.07, oracle.state.snow_rate_mm_s, oracle.state.rain_rate_mm_s, oracle.state.air_temperature_c, 1.0, 1.0, 1.0, 0.0, 0.002):
			return false
		if not actual.configure(pair[1]) or not oracle.configure(pair[1]):
			return false
		var boundary_ok: bool = same_stores(actual.memory.snapshot(), oracle.memory.snapshot())
		if not actual.advance(0.06) or not actual.advance(0.04) or not oracle.advance(0.1):
			return false
		var ok: bool = boundary_ok and same_stores(actual.memory.snapshot(), oracle.memory.snapshot())
		print("forcing boundary ", pair[0].get("precipitation", "clear"), " -> ", pair[1].get("precipitation", "clear"), ": ", "PASS" if ok else "FAIL", " received=", actual.memory.received_mm, " expected=", oracle.memory.received_mm)
		if not ok:
			failed += 1
	# Refreshing only visual controls must not subdivide a physical integration step.
	var refresh = Model.new()
	var continuous = Model.new()
	var changed := rain.duplicate(true)
	changed["weather_intensity"] = 0.9
	changed["fog_strength"] = 0.8
	changed["cloud_cover"] = 0.9
	changed["wind_mps"] = [3.0, 0.0, 1.0]
	if not refresh.configure(rain, true) or not continuous.configure(rain, true) or not refresh.advance(0.03):
		return false
	var untouched: Dictionary = refresh.memory.snapshot()
	if not refresh.configure(changed) or refresh.memory.snapshot() != untouched or not refresh.advance(0.07) or not continuous.advance(0.1) or not same_stores(refresh.memory.snapshot(), continuous.memory.snapshot()):
		return false
	# Invalid reconfiguration leaves both old forcing and pending time intact.
	if not refresh.advance(0.02):
		return false
	var prior: Dictionary = refresh.snapshot()
	if refresh.configure({"temperature_c": NAN}) or refresh.snapshot() != prior or not refresh.advance(0.08) or not continuous.advance(0.1) or not same_stores(refresh.memory.snapshot(), continuous.memory.snapshot()):
		return false
	# Explicit diagnostic reset discards pre-reset elapsed time and seeds fresh stores.
	if not refresh.advance(0.04) or not refresh.configure(dry, true) or not continuous.configure(dry, true) or not refresh.advance(0.06) or not continuous.advance(0.06) or not same_stores(refresh.memory.snapshot(), continuous.memory.snapshot()):
		return false
	print("visual refresh, rejected configure, diagnostic reset: PASS")
	return failed == 0

func same_stores(a: Dictionary, b: Dictionary) -> bool:
	for key: String in ["snow_water_equivalent_mm", "surface_water_mm", "removed_mm", "received_mm"]:
		if absf(float(a[key]) - float(b[key])) > 0.000000001:
			return false
	return true

func atmosphere_contract() -> bool:
	var rain := {"precipitation":"rain", "weather_intensity":0.9,"wetness":0.8,"cloud_cover":0.9,"fog_strength":0.7,"rain_rate_mm_s":0.02}
	var storm := rain.duplicate(true)
	storm["atmosphere"]={"fog_density_max":0.03,"cloud_layer":true,"lightning":{"period_s":12.0,"onset_s":2.0,"duration_s":0.5,"energy":1.3}}
	var a = Model.new()
	var b = Model.new()
	if not a.configure(storm,true) or not b.configure(rain,true) or a.snapshot()!=b.snapshot():
		return false
	for i in 19:
		a.advance_visual(0.1)
	if a.flash_energy()!=0.0:
		return false
	for i in 19:
		b.advance_visual(0.1)
	var unchanged: Dictionary = a.snapshot()
	var before: Dictionary = a.atmosphere_snapshot()
	if not a.configure(storm) or before!=a.atmosphere_snapshot():
		return false
	for bad in [{"fog_density_max":NAN,"cloud_layer":true},{"fog_density_max":0.03,"cloud_layer":1},{"fog_density_max":0.09,"cloud_layer":true},{"fog_density_max":0.03,"cloud_layer":false,"lightning":storm["atmosphere"]["lightning"]},{"fog_density_max":0.03,"cloud_layer":true,"lightning":{"period_s":4.0,"onset_s":3.9,"duration_s":0.5,"energy":1.0}}]:
		var invalid := rain.duplicate(true)
		invalid["atmosphere"]=bad
		if a.configure(invalid) or a.snapshot()!=unchanged or a.atmosphere_snapshot()!=before:
			return false
	if a.advance_visual(NAN) or a.advance_visual(-0.1) or a.advance_visual(1.0) or a.atmosphere_snapshot()!=before:
		return false
	for i in 2:
		a.advance_visual(0.095)
	if not is_equal_approx(a.flash_energy(),1.3) or a.snapshot()!=unchanged:
		return false
	for i in 6:
		a.advance_visual(0.1)
	if a.flash_energy()!=0.0 or a.snapshot()!=unchanged:
		return false
	if not a.configure(storm,true) or a.atmosphere_snapshot()["visual_time_s"]!=0.0:
		return false
	var dry := {"wetness":0.0}
	if not a.configure(dry) or a.atmosphere_snapshot()["enabled"] or a.memory.water_mm<=0.0:
		return false
	print("Optional atmosphere isolation, rejection, bounded pulse and reset: PASS")
	return true
